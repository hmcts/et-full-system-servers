import argparse
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / 'bin/kubernetes'))
bootstrap = MODULE['bootstrap_database']
deploy = MODULE['deploy']


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.resource_output = None
        self.statuses = [{'conditions': [{'type': 'Complete', 'status': 'True'}]}]
        self.config = {'name': 'api', 'release': 'et-local-api', 'workload': 'et-local-api-base',
                       'bootstrapDatabase': True, 'image': 'api:latest', 'imageValues': ['base.image'],
                       'values': Path('values.local.yaml'), 'waitForRollout': True}
        self.pod = {'containers': [{'name': 'api', 'image': 'api:latest',
                                  'env': [{'name': 'DB_HOST', 'value': 'postgres'}],
                                  'envFrom': [{'secretRef': {'name': 'api-db'}}],
                                  'readinessProbe': {'httpGet': {'path': '/health', 'port': 8080}},
                                  'lifecycle': {'postStart': {'exec': {'command': ['web-only']}}}}],
                    'volumes': [{'name': 'config', 'emptyDir': {}}],
                    'serviceAccountName': 'api', 'restartPolicy': 'Always'}
        self.resources = {'kind': 'List', 'items': [
            {'kind': 'Deployment', 'metadata': {'name': 'et-local-api-base'},
             'spec': {'template': {'spec': self.pod}}}]}

    def fake_run(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        output = ''
        if args[:2] == ('helm', 'template'):
            output = 'rendered chart'
        elif '--dry-run=client' in args:
            output = self.resource_output if self.resource_output is not None else json.dumps(self.resources)
        elif 'get' in args and 'job' in args:
            output = json.dumps({'status': self.statuses.pop(0)})
        return subprocess.CompletedProcess(args, 0, output)

    def invoke(self):
        args = argparse.Namespace(domain=None, https_port=None, production=False,
                                  context='test-context', all=False)
        with patch.dict(deploy.__globals__, run=self.fake_run), patch('time.sleep'):
            deploy(self.config, Path('chart'), args)

    def test_bootstrap_inherits_web_configuration_and_finishes_before_helm(self):
        self.statuses.insert(0, {'active': 1})
        self.invoke()
        creation = next(kwargs for args, kwargs in self.calls if args[-3:] == ('create', '-f', '-'))
        job = json.loads(creation['input'])
        pod = job['spec']['template']['spec']
        container = pod['containers'][0]
        self.assertEqual(container['image'], 'api:latest')
        self.assertEqual(container['env'], self.pod['containers'][0]['env'])
        self.assertEqual(container['envFrom'], self.pod['containers'][0]['envFrom'])
        self.assertEqual(pod['volumes'], self.pod['volumes'])
        self.assertEqual(pod['serviceAccountName'], 'api')
        self.assertEqual(pod['restartPolicy'], 'Never')
        self.assertNotIn('readinessProbe', container)
        self.assertNotIn('lifecycle', container)
        self.assertEqual(container['command'], ['/bin/bash', '-ec'])
        self.assertEqual(container['args'], ['bundle exec rake db:create && bundle exec rake db:migrate:with_data && bundle exec rake db:seed'])
        self.assertEqual(job['spec']['backoffLimit'], 0)
        self.assertEqual(self.calls[-1][0][:2], ('helm', 'upgrade'))
        for args, _ in self.calls:
            if args[0] == 'kubectl':
                self.assertEqual(args[args.index('--context') + 1], 'test-context')
        self.assertTrue(any('delete' in args and 'job' in args for args, _ in self.calls))

    def test_kubectl_consecutive_json_documents_allow_bootstrap_and_deployment(self):
        service = {'apiVersion': 'v1', 'kind': 'Service', 'metadata': {'name': 'api'}}
        deployment = self.resources['items'][0]
        self.resource_output = ('  \n' + json.dumps(service, indent=2) + '\n' +
                                json.dumps(deployment, indent=2) + '\n  ')
        self.invoke()
        self.assertTrue(any(args[-3:] == ('create', '-f', '-') for args, _ in self.calls))
        self.assertEqual(self.calls[-1][0][:2], ('helm', 'upgrade'))

    def test_failure_prints_logs_and_prevents_helm_deployment(self):
        self.statuses = [{'failed': 1}]
        with self.assertRaisesRegex(ValueError, 'bootstrap failed'):
            self.invoke()
        self.assertFalse(any(args[:2] == ('helm', 'upgrade') for args, _ in self.calls))
        self.assertIn('logs', self.calls[-1][0])

    def test_timeout_prevents_helm_deployment(self):
        with patch('time.monotonic', side_effect=[0, 331]):
            with self.assertRaisesRegex(ValueError, 'bootstrap timed out'):
                self.invoke()
        self.assertFalse(any(args[:2] == ('helm', 'upgrade') for args, _ in self.calls))
        self.assertIn('logs', self.calls[-1][0])

    def test_other_profiles_keep_existing_deployment_behaviour(self):
        self.config.pop('bootstrapDatabase')
        self.invoke()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][0][:2], ('helm', 'upgrade'))

    def test_missing_web_deployment_stops_before_creating_job(self):
        self.resources['items'] = []
        with self.assertRaisesRegex(ValueError, 'expected one rendered web Deployment'):
            self.invoke()
        self.assertFalse(any('delete' in args for args, _ in self.calls))


if __name__ == '__main__':
    unittest.main()
