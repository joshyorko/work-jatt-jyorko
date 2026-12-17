"""Offline checks for the devcontainer and opt-in desktop Compose profiles."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from devcontainer_config import compose_config

ROOT = Path(__file__).resolve().parents[1]


class DevcontainerComposeTests(unittest.TestCase):
    def test_primary_container_does_not_configure_review_or_kvm_runtime(self):
        config = json.loads((ROOT / '.devcontainer/devcontainer.json').read_text())
        primary = compose_config()['services'][config['service']]
        environment = primary['environment']
        self.assertFalse(primary.get('privileged', False))
        self.assertFalse(any(device['target'] == '/dev/kvm' for device in primary.get('devices', [])))
        self.assertFalse(any(key.startswith(('REVIEW_', 'LUNA_FACTORY_')) for key in environment))

    def test_desktop_is_opt_in_and_shares_primary_checkout(self):
        config = json.loads((ROOT / '.devcontainer/devcontainer.json').read_text())
        self.assertEqual(set(compose_config()['services']), {'work-jatt'})
        services = compose_config(desktop=True)['services']
        self.assertEqual(config['service'], 'work-jatt')
        desktop_config = json.loads((ROOT / '.devcontainer/webtop/devcontainer.json').read_text())
        self.assertEqual(config['workspaceMount'], '')
        self.assertEqual(desktop_config['workspaceMount'], '')
        self.assertEqual(desktop_config['workspaceFolder'], config['workspaceFolder'])
        self.assertEqual(config['runServices'], ['work-jatt'])
        self.assertIn('webtop:3000', config['forwardPorts'])
        for name in ('work-jatt', 'webtop'):
            self.assertTrue(any(volume.get('source') == str(ROOT)
                                and volume['target'] == config['workspaceFolder']
                                for volume in services[name]['volumes']))
        self.assertTrue(any(volume['target'] == '/webtop-extensions'
                            for volume in services['webtop']['volumes']))

    def test_webtop_device_mapping_defaults_to_cpu_and_accepts_drm(self):
        profile = ROOT / '.devcontainer/webtop'
        environment = dict(os.environ, WEBTOP_PROJECT_NAME='work-jatt-test',
                           WEBTOP_WORKSPACE_DIR=str(ROOT))
        for mapping in ('', '/dev/dri:/dev/dri'):
            with self.subTest(mapping=mapping):
                output = subprocess.check_output(
                    ['docker', 'compose', '--env-file', '/dev/null',
                     '-f', str(profile / 'compose.yaml'), 'config', '--format', 'json'],
                    env=dict(environment, WEBTOP_DRM_DEVICE=mapping), text=True)
                webtop = json.loads(output)['services']['webtop']
                device = '/dev/dri' if mapping else '/dev/null'
                self.assertEqual([item['source'] for item in webtop['devices']], [device])
