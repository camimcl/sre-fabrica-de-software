"""Phase B: load generation engine tests against a local HTTP target.

No external network is used. A deterministic HTTP server runs on an ephemeral
localhost port. The engine's synchronous persistence uses a shared in-memory
SQLite engine, injected by monkeypatching get_engine in the engine module.
"""

import asyncio
import json
from decimal import Decimal
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, select, event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.types import ControlStrategy, ExecutionStatus, UserRole
from app.modules.auth.models import User
from app.modules.control.models import ControlDecision
from app.modules.intelligence.contracts import RiskPredictionResult
from app.modules.intelligence.models import RiskPrediction
from app.modules.load_tests import engine as load_engine
from app.modules.load_tests.models import TestExecution, TestScenario
from app.modules.load_tests.target import capture_target
from app.modules.metrics.models import MetricWindow
from app.modules.projects.models import Endpoint, Project


class _Handler(BaseHTTPRequestHandler):
    status_code = 200
    delay_seconds = 0.0

    def do_GET(self):  # noqa: N802
        if _Handler.delay_seconds:
            time.sleep(_Handler.delay_seconds)
        self.send_response(_Handler.status_code)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):  # silence
        return


@pytest.fixture
def target() -> Iterator[str]:
    _Handler.status_code = 200
    _Handler.delay_seconds = 0.0
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        yield f"http://127.0.0.1:{port}/"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def db_engine(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(load_engine, "get_engine", lambda: engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def _seed(factory: sessionmaker, base_url: str, **scenario_over) -> uuid4:
    with factory() as db:
        user = User(
            full_name="QA",
            email=f"qa-{uuid4()}@example.org",
            password_hash="x",
            role=UserRole.QA,
        )
        db.add(user)
        db.flush()
        project = Project(owner_id=user.id, name="P")
        db.add(project)
        db.flush()
        endpoint = Endpoint(
            project_id=project.id,
            name="target",
            base_url=base_url,
            http_method="GET",
            authorization_confirmed=True,
            authorization_evidence="ok",
        )
        db.add(endpoint)
        db.flush()
        scenario_fields = {
            "duration_seconds": 2,
            "initial_concurrency": 2,
            "max_concurrency": 4,
            "ramp_up_per_window": 1,
            "timeout_ms": 1000,
            "p95_limit_ms": 800,
            "error_rate_limit": "0.5",
            "strategy": ControlStrategy.RULES,
        }
        scenario_fields.update(scenario_over)
        scenario = TestScenario(
            project_id=project.id,
            endpoint_id=endpoint.id,
            created_by=user.id,
            name="S",
            **scenario_fields,
        )
        db.add(scenario)
        db.flush()
        execution = TestExecution(
            scenario_id=scenario.id,
            initiated_by=user.id,
            status=ExecutionStatus.RUNNING,
            strategy=scenario.strategy,
            duration_seconds=scenario.duration_seconds,
            initial_concurrency=scenario.initial_concurrency,
            max_concurrency=scenario.max_concurrency,
            ramp_up_per_window=scenario.ramp_up_per_window,
            timeout_ms=scenario.timeout_ms,
            p95_limit_ms=scenario.p95_limit_ms,
            error_rate_limit=scenario.error_rate_limit,
            authorization_acknowledged=True,
            target_snapshot=capture_target(endpoint),
        )
        db.add(execution)
        db.commit()
        return execution.id


def _windows(factory: sessionmaker, execution_id) -> list[MetricWindow]:
    with factory() as db:
        return list(
            db.scalars(
                select(MetricWindow)
                .where(MetricWindow.execution_id == execution_id)
                .order_by(MetricWindow.sequence_number)
            )
        )


def _status(factory: sessionmaker, execution_id) -> ExecutionStatus:
    with factory() as db:
        return db.get(TestExecution, execution_id).status


def _decisions(factory: sessionmaker, execution_id) -> list[ControlDecision]:
    with factory() as db:
        return list(
            db.scalars(
                select(ControlDecision)
                .join(MetricWindow)
                .where(MetricWindow.execution_id == execution_id)
                .order_by(MetricWindow.sequence_number)
            )
        )


def _predictions(factory: sessionmaker, execution_id) -> list[RiskPrediction]:
    with factory() as db:
        return list(
            db.scalars(
                select(RiskPrediction)
                .join(MetricWindow)
                .where(MetricWindow.execution_id == execution_id)
                .order_by(MetricWindow.sequence_number)
            )
        )


def test_engine_completes_and_records_windows(db_engine, target) -> None:
    execution_id = _seed(db_engine, target)
    event = asyncio.Event()
    asyncio.run(load_engine.run_execution(execution_id, event))

    assert _status(db_engine, execution_id) == ExecutionStatus.COMPLETED
    with db_engine() as db:
        recorded = json.loads(db.get(TestExecution, execution_id).target_snapshot)
        assert recorded["base_url"] == target
        assert recorded["http_method"] == "GET"
        assert recorded["window_duration_ms"] == load_engine.WINDOW_DURATION_MS
    windows = _windows(db_engine, execution_id)
    assert len(windows) >= 1
    first = windows[0]
    assert first.request_count > 0
    assert first.success_count == first.request_count  # target returns 200
    assert 0 <= float(first.error_rate) <= 1
    assert len(_decisions(db_engine, execution_id)) == len(windows)


def test_load_plan_is_read_only_and_uses_creation_snapshot(db_engine, target, monkeypatch) -> None:
    execution_id = _seed(db_engine, target)
    with db_engine() as db:
        execution = db.get(TestExecution, execution_id)
        snapshot = execution.target_snapshot
        scenario = db.get(TestScenario, execution.scenario_id)
        replacement = Endpoint(
            project_id=scenario.project_id, name="Replacement",
            base_url="http://127.0.0.1:9/should-not-be-used", http_method="POST",
            authorization_confirmed=True, authorization_evidence="test",
        )
        db.add(replacement)
        db.flush()
        scenario.endpoint_id = replacement.id
        db.commit()

    def reject_write(*args, **kwargs):
        raise AssertionError("Loading a plan must not commit")

    statements = []
    def record_sql(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement.lstrip().split()[0].upper())

    engine = db_engine.kw["bind"]
    event.listen(engine, "before_cursor_execute", record_sql)
    try:
        with monkeypatch.context() as patch:
            patch.setattr(Session, "commit", reject_write)
            # SQLAlchemy may call flush as a no-op before SELECT; inspect SQL too.
            plan = load_engine._load_plan(execution_id)
            assert load_engine._load_plan(execution_id) == plan
        assert statements and set(statements) == {"SELECT"}
    finally:
        event.remove(engine, "before_cursor_execute", record_sql)
    assert plan["base_url"] == target
    assert plan["http_method"] == "GET"
    assert plan["window_duration_ms"] == json.loads(snapshot)["window_duration_ms"]
    with db_engine() as db:
        assert db.get(TestExecution, execution_id).target_snapshot == snapshot


def test_engine_rejects_changed_target_without_refreshing_snapshot(db_engine, target) -> None:
    execution_id = _seed(db_engine, target)
    with db_engine() as db:
        execution = db.get(TestExecution, execution_id)
        snapshot = execution.target_snapshot
        endpoint = db.get(Endpoint, UUID(json.loads(snapshot)["endpoint_id"]))
        endpoint.base_url = "http://127.0.0.1:9/changed"
        db.commit()
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))
    assert _status(db_engine, execution_id) == ExecutionStatus.FAILED
    assert not _windows(db_engine, execution_id)
    with db_engine() as db:
        assert db.get(TestExecution, execution_id).target_snapshot == snapshot


def test_engine_counts_errors(db_engine, target, monkeypatch) -> None:
    monkeypatch.setattr(_Handler, "status_code", 500)
    execution_id = _seed(db_engine, target)
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))

    windows = _windows(db_engine, execution_id)
    assert windows
    # every response is a 500 -> failures, error_rate should be high
    assert float(windows[0].error_rate) > 0.5


def test_engine_counts_timeouts(db_engine, target, monkeypatch) -> None:
    monkeypatch.setattr(_Handler, "delay_seconds", 0.3)
    execution_id = _seed(db_engine, target, timeout_ms=50)
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))

    windows = _windows(db_engine, execution_id)
    assert windows
    assert windows[0].timeout_count > 0


def test_engine_respects_max_concurrency(db_engine, target) -> None:
    execution_id = _seed(
        db_engine, target, initial_concurrency=3, max_concurrency=3, ramp_up_per_window=5
    )
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))
    windows = _windows(db_engine, execution_id)
    assert all(w.concurrency <= 3 for w in windows)


def test_engine_cancellation_is_effective(db_engine, target, monkeypatch) -> None:
    monkeypatch.setattr(_Handler, "delay_seconds", 0.05)
    execution_id = _seed(db_engine, target, duration_seconds=30)
    event = asyncio.Event()

    async def drive() -> None:
        task = asyncio.create_task(load_engine.run_execution(execution_id, event))
        await asyncio.sleep(0.2)
        event.set()  # emergency stop
        await asyncio.wait_for(task, timeout=10)

    asyncio.run(drive())
    assert _status(db_engine, execution_id) == ExecutionStatus.CANCELLED
    windows = _windows(db_engine, execution_id)
    assert windows
    assert windows[-1].window_duration_ms < load_engine.WINDOW_DURATION_MS


def test_engine_fails_on_unauthorized_endpoint(db_engine, target) -> None:
    execution_id = _seed(db_engine, target)
    # flip the endpoint to unauthorized
    with db_engine() as db:
        execution = db.get(TestExecution, execution_id)
        scenario = db.get(TestScenario, execution.scenario_id)
        endpoint = db.get(Endpoint, scenario.endpoint_id)
        endpoint.authorization_confirmed = False
        db.commit()

    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))
    assert _status(db_engine, execution_id) == ExecutionStatus.FAILED


def test_aggregator_math() -> None:
    agg = load_engine.WindowAggregator()
    agg.add(load_engine.RequestOutcome(latency_ms=10, is_success=True, is_timeout=False))
    agg.add(load_engine.RequestOutcome(latency_ms=20, is_success=False, is_timeout=True))
    assert agg.request_count == 2
    assert agg.success_count == 1
    assert agg.timeout_count == 1
    assert float(agg.error_rate()) == 0.5


def test_window_cpu_percent_is_measured_and_bounded() -> None:
    agg = load_engine.WindowAggregator()
    deadline = load_engine.time.perf_counter() + 0.05
    while load_engine.time.perf_counter() < deadline:
        pass  # consome CPU de propósito
    value = load_engine._local_cpu_percent(agg.cpu_started, agg.wall_started)
    assert Decimal("0") < value <= Decimal("100")
    assert load_engine._local_cpu_percent(0.0, load_engine.time.perf_counter() + 10) == Decimal("0")


def test_window_maintains_configured_concurrency() -> None:
    class _Response:
        status_code = 200

    class _Stream:
        def __init__(self, client):
            self.client = client

        async def __aenter__(self):
            self.client.active += 1
            self.client.peak = max(self.client.peak, self.client.active)
            await asyncio.sleep(0.03)
            return _Response()

        async def __aexit__(self, *_):
            self.client.active -= 1

    class _Client:
        active = 0
        peak = 0

        def stream(self, *_):
            return _Stream(self)

    client = _Client()
    aggregator = load_engine.WindowAggregator()
    asyncio.run(
        load_engine._run_window(
            client=client,
            method="GET",
            url="http://local.test",
            concurrency=4,
            window_seconds=0.08,
            aggregator=aggregator,
            cancel_event=asyncio.Event(),
        )
    )
    assert client.peak == 4
    assert aggregator.request_count >= 4


def test_ai_hybrid_persists_prediction_and_control_decision(
    db_engine, target, monkeypatch
) -> None:
    class _Predictor:
        def predict_risk(self, _):
            return RiskPredictionResult(
                probability=0.90,
                predicted_degradation=True,
                model_version="test",
                inference_latency_ms=1,
            )

    model_id = uuid4()
    monkeypatch.setattr(
        load_engine,
        "_load_approved_predictor",
        lambda _: (model_id, _Predictor()),
    )
    execution_id = _seed(
        db_engine,
        target,
        duration_seconds=1,
        strategy=ControlStrategy.AI_HYBRID,
    )
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))

    predictions = _predictions(db_engine, execution_id)
    decisions = _decisions(db_engine, execution_id)
    assert predictions
    assert len(predictions) == len(decisions)
    assert all(decision.strategy == ControlStrategy.AI_HYBRID for decision in decisions)
    assert decisions[0].next_concurrency < decisions[0].previous_concurrency


def test_ai_hybrid_falls_back_to_rules_without_approved_model(
    db_engine, target
) -> None:
    execution_id = _seed(
        db_engine,
        target,
        duration_seconds=1,
        strategy=ControlStrategy.AI_HYBRID,
    )
    asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))

    assert not _predictions(db_engine, execution_id)
    decisions = _decisions(db_engine, execution_id)
    assert decisions
    assert all(decision.strategy == ControlStrategy.RULES for decision in decisions)
    assert "Fallback" in decisions[0].reason


def test_prediction_database_failure_is_not_reported_as_inference_fallback(
    db_engine, target, monkeypatch, tmp_path
) -> None:
    from test_intelligence import _seed_windows
    from app.modules.intelligence.training import train_candidate, approve_candidate

    monkeypatch.setenv('LOADFORGE_MODEL_DIR', str(tmp_path))
    with db_engine() as db:
        _seed_windows(db)
        approve_candidate(db, train_candidate(db))
    execution_id = _seed(db_engine, target, duration_seconds=1, strategy=ControlStrategy.AI_HYBRID)
    database = db_engine.kw['bind']

    def reject_prediction(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO risk_predictions'):
            raise OperationalError(statement, parameters, RuntimeError('injected storage failure'))

    event.listen(database, 'before_cursor_execute', reject_prediction)
    try:
        asyncio.run(load_engine.run_execution(execution_id, asyncio.Event()))
    finally:
        event.remove(database, 'before_cursor_execute', reject_prediction)
    with db_engine() as db:
        execution = db.get(TestExecution, execution_id)
        assert execution.status == ExecutionStatus.FAILED
        assert execution.cancellation_reason == 'Falha de persistência durante a execução.'
    assert not _predictions(db_engine, execution_id)
    assert not _decisions(db_engine, execution_id)
