"""Cria a primeira conta QA sem prompt interativo (lido via stdin pelo contêiner da API)."""
import getpass
import os
import runpy
import sys

getpass.getpass = lambda *args, **kwargs: os.environ['LF_PW']
sys.argv = ['app.cli', 'create-qa', '--name', 'QA Grupo 21', '--email', os.environ['LF_EMAIL']]
runpy.run_module('app.cli', run_name='__main__')
