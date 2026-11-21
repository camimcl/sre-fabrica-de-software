import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'

import { api } from './api'
import { messageForUser } from './presentation'
import SprintFivePanel from './SprintFivePanel'
import SprintSixReportsPanel from './SprintSixReportsPanel'
import SprintSevenPanel from './SprintSevenPanel'

type Role = 'QA' | 'VIEWER'
type View = 'projects' | 'tests' | 'reports' | 'dashboard' | 'users'
type User = { id: string; full_name: string; email: string; role: Role }
type Project = {
  id: string
  owner_id: string
  name: string
  description: string | null
}
type Endpoint = {
  id: string
  project_id: string
  name: string
  base_url: string
  http_method: string
  authorization_confirmed: boolean
  authorization_evidence: string | null
}
type ProjectForm = { name: string; description: string }
type EndpointForm = {
  name: string
  base_url: string
  http_method: string
  authorization_confirmed: boolean
  authorization_evidence: string
}
type UserForm = { full_name: string; email: string; password: string; role: Role }

const blankProject: ProjectForm = { name: '', description: '' }
const blankEndpoint: EndpointForm = {
  name: '',
  base_url: '',
  http_method: 'GET',
  authorization_confirmed: false,
  authorization_evidence: '',
}
const blankUser: UserForm = { full_name: '', email: '', password: '', role: 'VIEWER' }

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem('loadforge-token') || '')
  const [user, setUser] = useState<User | null>(null)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [auth, setAuth] = useState({ full_name: '', email: '', password: '' })
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [projectForm, setProjectForm] = useState<ProjectForm>(blankProject)
  const [editingProject, setEditingProject] = useState<string | null>(null)
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [endpointForm, setEndpointForm] = useState<EndpointForm>(blankEndpoint)
  const [editingEndpoint, setEditingEndpoint] = useState<string | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [userForm, setUserForm] = useState<UserForm>(blankUser)
  const [editingUser, setEditingUser] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const [activeView, setActiveView] = useState<View>('projects')
  const endpointContext = useRef(0)

  useEffect(() => {
    endpointContext.current += 1
  }, [selectedId, token])

  const selectedProject = projects.find((project) => project.id === selectedId)
  const canEdit = user?.role === 'QA' && selectedProject?.owner_id === user.id
  const qaCount = users.filter((entry) => entry.role === 'QA').length
  const viewCopy: Record<View, { eyebrow: string, title: string, description: string }> = {
    projects: { eyebrow: 'Configuração', title: 'Projetos e endpoints', description: 'Organize os alvos autorizados antes de executar qualquer carga.' },
    tests: { eyebrow: 'Operação', title: 'Cenários e controle adaptativo', description: 'Execute carga, acompanhe métricas e administre o modelo local.' },
    reports: { eyebrow: 'Evidências', title: 'Histórico e relatórios', description: 'Meça e compare as estratégias Fixa, Regras e IA híbrida em condições equivalentes.' },
    dashboard: { eyebrow: 'Acompanhamento', title: 'Dashboard e auditoria', description: 'Indicadores reais, consultas com filtros, exportação e histórico de operações.' },
    users: { eyebrow: 'Administração', title: 'Usuários e acesso', description: 'Gerencie perfis e permissões do ambiente.' },
  }

  const report = useCallback((error: unknown) => {
    setNotice(messageForUser(typeof error === 'string' ? error : error instanceof Error ? error.message : 'Ocorreu um erro inesperado.'))
  }, [])

  async function refreshProjects(accessToken: string) {
    const rows = await api<Project[]>('/projects', 'GET', undefined, accessToken)
    setProjects(rows)
    setSelectedId((current) => current && rows.some((row) => row.id === current) ? current : rows[0]?.id ?? null)
  }

  async function refreshEndpoints(projectId: string, accessToken: string) {
    const context = endpointContext.current
    const rows = await api<Endpoint[]>(`/projects/${projectId}/endpoints`, 'GET', undefined, accessToken)
    if (context === endpointContext.current) setEndpoints(rows)
  }

  async function refreshUsers(accessToken: string, currentUser: User) {
    if (currentUser.role === 'QA') {
      setUsers(await api<User[]>('/users', 'GET', undefined, accessToken))
      return
    }
    setUsers([await api<User>('/auth/me', 'GET', undefined, accessToken)])
  }

  useEffect(() => {
    if (!token) return
    let active = true
    Promise.all([
      api<User>('/auth/me', 'GET', undefined, token),
      api<Project[]>('/projects', 'GET', undefined, token),
    ]).then(([currentUser, rows]) => {
      if (!active) return
      setUser(currentUser)
      setProjects(rows)
      setSelectedId(rows[0]?.id ?? null)
      if (currentUser.role === 'QA') {
        api<User[]>('/users', 'GET', undefined, token).then((items) => { if (active) setUsers(items) }).catch((error) => { if (active) report(error) })
      } else {
        setUsers([currentUser])
      }
    }).catch((error) => {
      if (!active) return
      report(error)
      sessionStorage.removeItem('loadforge-token')
      setToken('')
      setUser(null)
    })
    return () => { active = false }
  }, [token])

  useEffect(() => {
    if (!token || !selectedId) {
      setEndpoints([])
      return
    }
    let active = true
    setEndpoints([])
    setEditingEndpoint(null)
    setEndpointForm(blankEndpoint)
    setEditingProject(null)
    setProjectForm(blankProject)
    api<Endpoint[]>(`/projects/${selectedId}/endpoints`, 'GET', undefined, token)
      .then((rows) => { if (active) setEndpoints(rows) })
      .catch((error) => { if (active) report(error) })
    return () => { active = false }
  }, [selectedId, token])

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice('')
    try {
      if (mode === 'register') {
        await api<User>('/auth/register', 'POST', auth)
        setMode('login')
        setNotice('Conta Visualizador criada. Entre com seu e-mail e senha.')
        return
      }
      const result = await api<{ access_token: string }>('/auth/login', 'POST', {
        email: auth.email, password: auth.password,
      })
      sessionStorage.setItem('loadforge-token', result.access_token)
      setToken(result.access_token)
      setAuth({ full_name: '', email: '', password: '' })
    } catch (error) {
      report(error)
    }
  }

  function logout() {
    sessionStorage.removeItem('loadforge-token')
    setToken('')
    setUser(null)
    setProjects([])
    setEndpoints([])
    setUsers([])
    setEditingUser(null)
    setUserForm(blankUser)
    setSelectedId(null)
    setEditingProject(null)
    setProjectForm(blankProject)
    setEditingEndpoint(null)
    setEndpointForm(blankEndpoint)
    setActiveView('projects')
    setNotice('Sessão encerrada neste navegador.')
  }

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    try {
      const path = editingProject ? `/projects/${editingProject}` : '/projects'
      const saved = await api<Project>(path, editingProject ? 'PUT' : 'POST', {
        name: projectForm.name,
        description: projectForm.description || null,
      }, token)
      await refreshProjects(token)
      setSelectedId(saved.id)
      setProjectForm(blankProject)
      setEditingProject(null)
      setNotice('Projeto salvo no banco de dados.')
    } catch (error) { report(error) }
  }

  async function removeProject(project: Project) {
    if (!window.confirm(`Excluir o projeto “${project.name}”?`)) return
    try {
      await api<void>(`/projects/${project.id}`, 'DELETE', undefined, token)
      await refreshProjects(token)
      setNotice('Projeto excluído.')
    } catch (error) { report(error) }
  }

  async function submitEndpoint(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedId) return
    const context = endpointContext.current
    try {
      const path = editingEndpoint
        ? `/projects/${selectedId}/endpoints/${editingEndpoint}`
        : `/projects/${selectedId}/endpoints`
      await api<Endpoint>(path, editingEndpoint ? 'PUT' : 'POST', {
        ...endpointForm,
        authorization_evidence: endpointForm.authorization_evidence || null,
      }, token)
      if (context !== endpointContext.current) return
      await refreshEndpoints(selectedId, token)
      if (context !== endpointContext.current) return
      setEndpointForm(blankEndpoint)
      setEditingEndpoint(null)
      setNotice('Endpoint salvo no banco de dados.')
    } catch (error) { if (context === endpointContext.current) report(error) }
  }

  async function removeEndpoint(endpoint: Endpoint) {
    if (!selectedId || !window.confirm(`Excluir o endpoint “${endpoint.name}”?`)) return
    const context = endpointContext.current
    try {
      await api<void>(`/projects/${selectedId}/endpoints/${endpoint.id}`, 'DELETE', undefined, token)
      if (context !== endpointContext.current) return
      await refreshEndpoints(selectedId, token)
      if (context !== endpointContext.current) return
      setNotice('Endpoint excluído.')
    } catch (error) { if (context === endpointContext.current) report(error) }
  }

  async function submitUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    try {
      if (editingUser) {
        const saved = await api<User>(`/users/${editingUser}`, 'PUT', {
          ...userForm,
          password: userForm.password || null,
        }, token)
        const currentUser = saved.id === user?.id ? saved : user
        if (currentUser) {
          setUser(currentUser)
          await refreshUsers(token, currentUser)
        }
        setEditingUser(null)
        setUserForm(blankUser)
        setNotice('Usuário atualizado no banco de dados.')
        return
      }
      await api<User>('/users', 'POST', userForm, token)
      if (user) await refreshUsers(token, user)
      setUserForm(blankUser)
      setNotice('Usuário criado no banco de dados.')
    } catch (error) { report(error) }
  }

  function editUser(entry: User) {
    setEditingUser(entry.id)
    setUserForm({
      full_name: entry.full_name,
      email: entry.email,
      password: '',
      role: entry.role,
    })
  }

  function cancelUserEdit() {
    setEditingUser(null)
    setUserForm(blankUser)
  }

  async function removeUser(entry: User) {
    const ownAccount = entry.id === user?.id
    const message = ownAccount
      ? 'Excluir sua própria conta? Esta ação encerrará a sessão.'
      : `Excluir o usuário “${entry.full_name}”?`
    if (!window.confirm(message)) return
    try {
      await api<void>(`/users/${entry.id}`, 'DELETE', undefined, token)
      if (ownAccount) {
        sessionStorage.removeItem('loadforge-token')
        setToken('')
        setUser(null)
        setProjects([])
        setEndpoints([])
        setUsers([])
        setEditingUser(null)
        setUserForm(blankUser)
        setNotice('Conta excluída e sessão encerrada.')
        return
      }
      if (user) await refreshUsers(token, user)
      if (editingUser === entry.id) cancelUserEdit()
      setNotice('Usuário excluído.')
    } catch (error) { report(error) }
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand"><span className="brand-mark">LF</span><div><strong>LoadForge</strong><small>Release Candidate · 1.0.0-rc.1</small></div></div>
        {user && <nav className="main-nav" aria-label="Navegação principal">
          <button className={activeView === 'projects' ? 'active' : ''} onClick={() => setActiveView('projects')}>Projetos</button>
          <button className={activeView === 'tests' ? 'active' : ''} onClick={() => setActiveView('tests')}>Execuções</button>
          <button className={activeView === 'reports' ? 'active' : ''} onClick={() => setActiveView('reports')}>Relatórios</button>
          <button className={activeView === 'dashboard' ? 'active' : ''} onClick={() => setActiveView('dashboard')}>Dashboard</button>
          <button className={activeView === 'users' ? 'active' : ''} onClick={() => setActiveView('users')}>Usuários</button>
        </nav>}
        {user && <div className="account"><span>{user.full_name} <em>{user.role === 'QA' ? 'QA' : 'Visualizador'}</em></span><button className="link-button" onClick={logout}>Sair</button></div>}
      </header>

      {!user ? (
        <main className="auth-layout">
          <div className="intro"><span className="eyebrow">Plataforma de confiabilidade</span><h1>Prepare testes de carga com controle.</h1><p>Cadastre projetos e alvos autorizados. O acesso de QA administra os registros; o Visualizador consulta os dados persistidos.</p><div className="intro-note">A conexão com o PostgreSQL e os perfis de acesso já fazem parte deste ambiente.</div></div>
          <section className="card auth-card">
            <div className="tabs"><button className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>Entrar</button><button className={mode === 'register' ? 'active' : ''} onClick={() => setMode('register')}>Criar conta</button></div>
            <h2>{mode === 'login' ? 'Acesse sua conta' : 'Criar acesso Visualizador'}</h2>
            <form onSubmit={submitAuth} className="stack">
              {mode === 'register' && <label>Nome completo<input required minLength={2} maxLength={160} value={auth.full_name} onChange={(event) => setAuth({ ...auth, full_name: event.target.value })} /></label>}
              <label>E-mail<input required type="email" value={auth.email} onChange={(event) => setAuth({ ...auth, email: event.target.value })} /></label>
              <label>Senha<input required type="password" minLength={mode === 'register' ? 12 : undefined} value={auth.password} onChange={(event) => setAuth({ ...auth, password: event.target.value })} /></label>
              <button className="primary" type="submit">{mode === 'login' ? 'Entrar' : 'Criar conta'}</button>
            </form>
            {mode === 'register' && <p className="helper">Contas de QA são criadas pelo responsável do ambiente ou por outro QA.</p>}
          </section>
        </main>
      ) : (
        <main className="workspace">
          <div className="page-heading"><div><span className="eyebrow">{viewCopy[activeView].eyebrow}</span><h1>{viewCopy[activeView].title}</h1><p>{viewCopy[activeView].description}</p></div><span className="role-pill">{user.role === 'QA' ? 'Acesso QA' : 'Somente leitura'}</span></div>
          <p className="helper">{user.role === 'VIEWER' ? 'Seu perfil consulta projetos, métricas e relatórios e permite editar apenas a própria conta. Alterações e execução de carga exigem QA proprietário.' : selectedProject && !canEdit ? 'Este projeto pertence a outro QA. Você pode consultar os dados; alterações e execuções são exclusivas do proprietário.' : 'Você pode administrar usuários e modelos. As alterações de projetos, cenários e execuções exigem a propriedade do projeto.'}</p>
          {(activeView === 'tests' || activeView === 'reports' || activeView === 'dashboard') && <div className="project-context"><div><span>Projeto ativo</span><strong>{selectedProject?.name ?? 'Nenhum projeto'}</strong></div><select aria-label="Projeto ativo" value={selectedId ?? ''} onChange={(event) => setSelectedId(event.target.value)}><option value="">Selecione um projeto</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></div>}
          {activeView === 'projects' && <div className="columns">
            <section className="card projects-card">
              <div className="section-heading"><h2>Projetos</h2><span>{projects.length}</span></div>
              {projects.length === 0 ? <p className="empty">Nenhum projeto cadastrado.</p> : <div className="project-list">{projects.map((project) => <button key={project.id} className={selectedId === project.id ? 'project-item selected' : 'project-item'} onClick={() => { setSelectedId(project.id); setEditingEndpoint(null); setEndpointForm(blankEndpoint) }}><strong>{project.name}</strong><small>{project.description || 'Sem descrição'}</small></button>)}</div>}
              {user.role === 'QA' && <form className="stack project-form" onSubmit={submitProject}><h3>{editingProject ? 'Editar projeto' : 'Novo projeto'}</h3><label>Nome<input required maxLength={120} value={projectForm.name} onChange={(event) => setProjectForm({ ...projectForm, name: event.target.value })} /></label><label>Descrição<textarea maxLength={5000} value={projectForm.description} onChange={(event) => setProjectForm({ ...projectForm, description: event.target.value })} /></label><div className="actions"><button className="primary" type="submit">Salvar projeto</button>{editingProject && <button type="button" onClick={() => { setEditingProject(null); setProjectForm(blankProject) }}>Cancelar</button>}</div></form>}
            </section>
            <section className="card detail-card">
              {selectedProject ? <>
                <div className="section-heading"><div><span className="eyebrow">Projeto selecionado</span><h2>{selectedProject.name}</h2></div>{canEdit && <div className="actions"><button onClick={() => { setEditingProject(selectedProject.id); setProjectForm({ name: selectedProject.name, description: selectedProject.description || '' }) }}>Editar</button><button className="danger" onClick={() => removeProject(selectedProject)}>Excluir</button></div>}</div>
                <p className="muted">{selectedProject.description || 'Sem descrição.'}</p>
                <div className="section-heading endpoint-heading"><h3>Endpoints</h3><span>{endpoints.length}</span></div>
                {endpoints.length === 0 ? <p className="empty">Nenhum endpoint cadastrado.</p> : <div className="endpoint-list">{endpoints.map((endpoint) => <article className="endpoint-item" key={endpoint.id}><div><strong>{endpoint.name}</strong><code>{endpoint.http_method} {endpoint.base_url}</code><small>{endpoint.authorization_confirmed ? 'Autorização registrada' : 'Autorização pendente'}</small></div>{canEdit && <div className="actions"><button onClick={() => { setEditingEndpoint(endpoint.id); setEndpointForm({ name: endpoint.name, base_url: endpoint.base_url, http_method: endpoint.http_method, authorization_confirmed: endpoint.authorization_confirmed, authorization_evidence: endpoint.authorization_evidence || '' }) }}>Editar</button><button className="danger" onClick={() => removeEndpoint(endpoint)}>Excluir</button></div>}</article>)}</div>}
                {canEdit && <form className="stack endpoint-form" onSubmit={submitEndpoint}><h3>{editingEndpoint ? 'Editar endpoint' : 'Novo endpoint'}</h3><div className="form-row"><label>Nome<input required maxLength={120} value={endpointForm.name} onChange={(event) => setEndpointForm({ ...endpointForm, name: event.target.value })} /></label><label>Método<select value={endpointForm.http_method} onChange={(event) => setEndpointForm({ ...endpointForm, http_method: event.target.value })}>{['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD'].map((method) => <option key={method}>{method}</option>)}</select></label></div><label>URL do alvo<input required type="url" placeholder="https://exemplo.com/api" value={endpointForm.base_url} onChange={(event) => setEndpointForm({ ...endpointForm, base_url: event.target.value })} /></label><label className="checkbox"><input type="checkbox" checked={endpointForm.authorization_confirmed} onChange={(event) => setEndpointForm({ ...endpointForm, authorization_confirmed: event.target.checked })} /> Autorização do alvo confirmada</label><label>Evidência da autorização<textarea required={endpointForm.authorization_confirmed} maxLength={5000} value={endpointForm.authorization_evidence} onChange={(event) => setEndpointForm({ ...endpointForm, authorization_evidence: event.target.value })} /></label><div className="actions"><button className="primary" type="submit">Salvar endpoint</button>{editingEndpoint && <button type="button" onClick={() => { setEditingEndpoint(null); setEndpointForm(blankEndpoint) }}>Cancelar</button>}</div></form>}
              </> : <p className="empty">Selecione ou crie um projeto para visualizar os endpoints.</p>}
            </section>
          </div>}
          {activeView === 'tests' && selectedProject && <SprintFivePanel key={selectedProject.id} token={token} projectId={selectedProject.id} endpoints={endpoints.filter((endpoint) => endpoint.project_id === selectedProject.id)} canEdit={canEdit} isQa={user.role === 'QA'} report={report} />}
          {activeView === 'tests' && !selectedProject && <p className="empty">Selecione ou crie um projeto antes de configurar cenários.</p>}
          {activeView === 'reports' && selectedProject && <SprintSixReportsPanel key={selectedProject.id} token={token} projectId={selectedProject.id} canEdit={canEdit} report={report} />}
          {activeView === 'reports' && !selectedProject && <p className="empty">Selecione um projeto para consultar o histórico e os relatórios.</p>}
          {activeView === 'dashboard' && selectedProject && <SprintSevenPanel key={selectedProject.id} token={token} projectId={selectedProject.id} isQa={user.role === 'QA'} report={report} />}
          {activeView === 'dashboard' && !selectedProject && <p className="empty">Selecione um projeto para visualizar o dashboard e a auditoria.</p>}
          {activeView === 'users' && <section className="card users-card standalone-card">
            <div className="section-heading">
              <div>
                <span className="eyebrow">{user.role === 'QA' ? 'Controle de acesso' : 'Dados da conta'}</span>
                <h2>{user.role === 'QA' ? 'Usuários' : 'Meu perfil'}</h2>
              </div>
              <span>{users.length}</span>
            </div>
            <div className="users-layout">
              <div className="user-list">
                {users.map((entry) => {
                  const canManage = user.role === 'QA' || entry.id === user.id
                  const lastQa = entry.role === 'QA' && qaCount === 1
                  return <div className="user-item" key={entry.id}>
                    <div className="user-summary">
                      <div><strong>{entry.full_name}</strong><small>{entry.email}</small></div>
                      <span className="role-pill">{entry.role === 'QA' ? 'QA' : 'Visualizador'}</span>
                    </div>
                    {canManage && <div className="actions user-actions">
                      <button onClick={() => editUser(entry)}>Editar</button>
                      <button
                        className="danger"
                        disabled={lastQa}
                        title={lastQa ? 'O último QA não pode ser excluído' : undefined}
                        onClick={() => removeUser(entry)}
                      >Excluir</button>
                    </div>}
                  </div>
                })}
              </div>
              {(user.role === 'QA' || editingUser) ? <form className="stack" onSubmit={submitUser}>
                <h3>{editingUser ? 'Editar usuário' : 'Novo usuário'}</h3>
                <label>Nome completo<input required minLength={2} maxLength={160} value={userForm.full_name} onChange={(event) => setUserForm({ ...userForm, full_name: event.target.value })} /></label>
                <label>E-mail<input required type="email" value={userForm.email} onChange={(event) => setUserForm({ ...userForm, email: event.target.value })} /></label>
                <div className="form-row">
                  <label>{editingUser ? 'Nova senha (opcional)' : 'Senha inicial'}<input required={!editingUser} type="password" minLength={12} value={userForm.password} onChange={(event) => setUserForm({ ...userForm, password: event.target.value })} /></label>
                  <label>Perfil<select disabled={user.role !== 'QA'} value={userForm.role} onChange={(event) => setUserForm({ ...userForm, role: event.target.value as Role })}><option value="VIEWER">Visualizador</option><option value="QA">QA</option></select></label>
                </div>
                <div className="actions">
                  <button className="primary" type="submit">{editingUser ? 'Salvar alterações' : 'Criar usuário'}</button>
                  {editingUser && <button type="button" onClick={cancelUserEdit}>Cancelar</button>}
                </div>
              </form> : <p className="empty profile-help">Use o botão Editar para atualizar seu nome, e-mail ou senha.</p>}
            </div>
          </section>}
        </main>
      )}
      {notice && <div className="notice" role="status"><span>{notice}</span><button aria-label="Fechar aviso" onClick={() => setNotice('')}>×</button></div>}
      <footer>LoadForge · Testes apenas em sistemas próprios ou autorizados.</footer>
    </div>
  )
}
