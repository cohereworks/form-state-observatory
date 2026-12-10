"""Workflow least-authority invariants for a public repository (issue #3, acceptance 3)."""
import re
from pathlib import Path

WORKFLOWS = sorted((Path(__file__).resolve().parents[1] / '.github' / 'workflows').glob('*.yml'))
WRITERS = {'engine-rerun.yml'}


def test_no_workflow_uses_pull_request_target():
    for workflow in WORKFLOWS:
        code = '\n'.join(line.split('#', 1)[0] for line in workflow.read_text(encoding='utf-8').splitlines())
        assert 'pull_request_target' not in code, workflow.name
        assert 'secrets.' not in code, f'{workflow.name}: no secrets are needed by any workflow'


def test_only_the_scheduled_ledger_job_can_write():
    for workflow in WORKFLOWS:
        text = workflow.read_text(encoding='utf-8')
        grants = set(re.findall(r'^\s*([a-z-]+): write\s*$', text, flags=re.M))
        if workflow.name in WRITERS:
            assert grants == {'contents'}, f'{workflow.name}: only contents:write is allowed'
            triggers = text.split('\non:', 1)[1].split('\npermissions:', 1)[0]
            assert 'pull_request' not in triggers and re.search(r'^\s+push:', triggers, flags=re.M) is None, \
                'a workflow holding a write token must not run on pull requests or pushes'
            assert "github.ref == 'refs/heads/main'" in text
        else:
            assert not grants, f'{workflow.name}: must stay read-only, found {grants}'
        assert re.search(r'^permissions:\n  contents: read$', text, flags=re.M), \
            f'{workflow.name}: top-level permissions must default to contents: read'


def test_workflows_keep_the_runner_convention():
    for workflow in WORKFLOWS:
        text = workflow.read_text(encoding='utf-8')
        runners = re.findall(r'runs-on: (\S+)', text)
        assert runners and set(runners) == {'blacksmith-2vcpu-ubuntu-2404'}, workflow.name
        assert len(re.findall(r'timeout-minutes: \d+', text)) == len(runners), f'{workflow.name}: every job needs a timeout'
