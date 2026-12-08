#    Licensed under the Apache License, Version 2.0 (the "License");
#    you may not use this file except in compliance with the License.
#    You may obtain a copy of the License at
#
#        http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS,
#    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#    See the License for the specific language governing permissions and
#    limitations under the License.

from importlib import metadata
import io
import os
from unittest import mock

from keystoneauth1 import fixture as ks_fixture
from oslotest import base
import requests
from requests_mock.contrib import fixture as rm_fixture

from mistralclient.standalone import shell

URL = 'http://mistral.example.com:8989/v2'

ENV_VARS = (
    'MISTRAL_URL', 'OS_MISTRAL_URL', 'MISTRAL_AUTH_TYPE', 'MISTRAL_AUTH_TOKEN',
    'MISTRAL_INSECURE', 'MISTRAL_CACERT', 'OS_PROFILE', 'KEYCLOAK_URL',
    'KEYCLOAK_REALM', 'OPENID_CLIENT_ID', 'OPENID_CLIENT_SECRET',
    'MISTRAL_USERNAME', 'MISTRAL_PASSWORD', 'OS_TARGET_INSECURE',
) + tuple(option[3] for option in shell.TARGET_OPTIONS)


def _clean_env(test):
    env = {k: v for k, v in os.environ.items() if k not in ENV_VARS}
    patcher = mock.patch.dict(os.environ, env, clear=True)
    patcher.start()
    test.addCleanup(patcher.stop)


class TestStandaloneShell(base.BaseTestCase):

    def setUp(self):
        super(TestStandaloneShell, self).setUp()

        _clean_env(self)

    def _shell(self, *argv):
        app = shell.MistralStandaloneShell()
        app.options, _ = app.parser.parse_known_args(list(argv))

        return app

    def test_commands_are_the_osc_commands(self):
        app = shell.MistralStandaloneShell()

        expected = {
            ep.name.replace('_', ' ')
            for ep in metadata.entry_points(group=shell.COMMANDS_NAMESPACE)
        }
        commands = set(name for name, _ in app.command_manager)

        self.assertTrue(expected)
        self.assertTrue(expected.issubset(commands))
        self.assertIn('workflow execution create', commands)

    def test_default_auth_none(self):
        kwargs = self._shell().client_kwargs()

        self.assertEqual(shell.DEFAULT_URL, kwargs['mistral_url'])
        self.assertEqual('keystone', kwargs['auth_type'])
        self.assertIsInstance(kwargs['session'], requests.Session)
        self.assertNotIn('auth_token', kwargs)
        self.assertNotIn('auth_url', kwargs)
        self.assertFalse(kwargs['insecure'])

    def test_url_from_env(self):
        os.environ['MISTRAL_URL'] = URL

        self.assertEqual(URL, self._shell().client_kwargs()['mistral_url'])

    def test_tls_options_from_env(self):
        os.environ['MISTRAL_INSECURE'] = 'true'
        os.environ['MISTRAL_CACERT'] = '/etc/ssl/ca.pem'

        kwargs = self._shell().client_kwargs()

        self.assertTrue(kwargs['insecure'])
        self.assertEqual('/etc/ssl/ca.pem', kwargs['cacert'])

    def test_auth_token(self):
        kwargs = self._shell(
            '--url', URL, '--auth-type', 'token', '--token', 'secret'
        ).client_kwargs()

        self.assertEqual(URL, kwargs['mistral_url'])
        self.assertEqual('secret', kwargs['auth_token'])
        self.assertNotIn('auth_url', kwargs)

    def test_auth_token_requires_token(self):
        app = self._shell('--auth-type', 'token')

        self.assertRaises(ValueError, app.client_kwargs)

    def test_keystone_is_refused(self):
        app = self._shell('--auth-type', 'keystone')

        self.assertRaises(ValueError, app.client_kwargs)

    def test_auth_keycloak(self):
        kwargs = self._shell(
            '--url', URL,
            '--auth-type', 'keycloak-oidc',
            '--keycloak-url', 'https://keycloak/auth',
            '--keycloak-realm', 'realm1',
            '--openid-client-id', 'mistral',
            '--openid-client-secret', 'client-secret',
            '--username', 'user1',
            '--password', 'pass1',
        ).client_kwargs()

        self.assertEqual('keycloak-oidc', kwargs['auth_type'])
        self.assertEqual('https://keycloak/auth', kwargs['auth_url'])
        self.assertEqual('realm1', kwargs['project_name'])
        self.assertEqual('mistral', kwargs['client_id'])
        self.assertEqual('client-secret', kwargs['client_secret'])
        self.assertEqual('user1', kwargs['username'])
        self.assertEqual('pass1', kwargs['api_key'])
        self.assertNotIn('session', kwargs)

    def test_auth_keycloak_missing_options(self):
        app = self._shell('--auth-type', 'keycloak-oidc',
                          '--keycloak-url', 'https://keycloak/auth')

        error = self.assertRaises(ValueError, app.client_kwargs)

        self.assertIn('--keycloak-realm', str(error))
        self.assertIn('--password', str(error))

    def test_auth_keycloak_with_target(self):
        kwargs = self._shell(
            '--auth-type', 'keycloak-oidc',
            '--keycloak-url', 'https://keycloak/auth',
            '--keycloak-realm', 'realm1',
            '--openid-client-id', 'mistral',
            '--username', 'user1',
            '--password', 'pass1',
            '--os-target-auth-url', 'https://keystone2/v3',
            '--os-target-username', 'cloud_user',
            '--os-target-password', 'cloud_pass',
        ).client_kwargs()

        self.assertEqual('keycloak-oidc', kwargs['auth_type'])
        self.assertEqual('https://keycloak/auth', kwargs['auth_url'])
        self.assertEqual('https://keystone2/v3', kwargs['target_auth_url'])
        self.assertEqual('cloud_user', kwargs['target_username'])
        self.assertEqual('cloud_pass', kwargs['target_api_key'])

    def test_target_cloud(self):
        kwargs = self._shell(
            '--os-target-auth-url', 'https://keystone2/v3',
            '--os-target-username', 'cloud_user',
            '--os-target-password', 'cloud_pass',
            '--os-target-project-name', 'cloud_project',
            '--os-target-insecure',
        ).client_kwargs()

        self.assertEqual('https://keystone2/v3', kwargs['target_auth_url'])
        self.assertEqual('cloud_user', kwargs['target_username'])
        self.assertEqual('cloud_pass', kwargs['target_api_key'])
        self.assertEqual('cloud_project', kwargs['target_project_name'])
        self.assertTrue(kwargs['target_insecure'])
        self.assertEqual('default', kwargs['target_user_domain_id'])
        self.assertEqual('default', kwargs['target_project_domain_id'])
        self.assertIsInstance(kwargs['session'], requests.Session)

    def test_no_target_options_by_default(self):
        kwargs = self._shell().client_kwargs()

        self.assertFalse([k for k in kwargs if k.startswith('target_')])


class TestStandaloneShellRequests(base.BaseTestCase):

    def setUp(self):
        super(TestStandaloneShellRequests, self).setUp()

        _clean_env(self)

        self.requests_mock = self.useFixture(rm_fixture.Fixture())

    def _run(self, *argv):
        stdout = io.StringIO()

        with mock.patch('sys.stdout', stdout):
            rc = shell.main(list(argv))

        return rc, stdout.getvalue()

    def test_token_is_sent(self):
        self.requests_mock.get(URL + '/workflows', json={'workflows': []})

        rc, _ = self._run('--url', URL, '--auth-type', 'token',
                          '--token', 'secret', 'workflow', 'list')

        self.assertEqual(0, rc)
        self.assertEqual(
            'secret',
            self.requests_mock.last_request.headers['X-Auth-Token']
        )

    def test_no_auth(self):
        self.requests_mock.get(URL + '/workflows', json={'workflows': []})

        rc, _ = self._run('--url', URL, 'workflow', 'list')

        self.assertEqual(0, rc)
        self.assertNotIn(
            'X-Auth-Token',
            self.requests_mock.last_request.headers
        )

    def test_keycloak_token_is_sent(self):
        token_url = ('https://keycloak/auth/realms/realm1/'
                     'protocol/openid-connect/token')
        self.requests_mock.post(token_url, json={'access_token': 'kc-token'})
        self.requests_mock.get(URL + '/workflows', json={'workflows': []})

        rc, _ = self._run(
            '--url', URL,
            '--auth-type', 'keycloak-oidc',
            '--keycloak-url', 'https://keycloak/auth',
            '--keycloak-realm', 'realm1',
            '--openid-client-id', 'mistral',
            '--username', 'user1',
            '--password', 'pass1',
            'workflow', 'list'
        )

        self.assertEqual(0, rc)
        self.assertEqual(
            'kc-token',
            self.requests_mock.last_request.headers['X-Auth-Token']
        )

    def test_keycloak_with_target_cloud(self):
        token_url = ('https://keycloak/auth/realms/realm1/'
                     'protocol/openid-connect/token')
        self.requests_mock.post(token_url, json={'access_token': 'kc-token'})

        target_url = 'https://keystone2/v3'
        target_token = ks_fixture.V3Token(
            user_id='cloud_user_id',
            project_id='cloud_project_id',
        )
        self.requests_mock.get(
            target_url,
            json=ks_fixture.V3Discovery(target_url)
        )
        self.requests_mock.post(
            target_url + '/auth/tokens',
            json=target_token,
            headers={'X-Subject-Token': 'target-token'}
        )
        self.requests_mock.get(URL + '/workflows', json={'workflows': []})

        rc, _ = self._run(
            '--url', URL,
            '--auth-type', 'keycloak-oidc',
            '--keycloak-url', 'https://keycloak/auth',
            '--keycloak-realm', 'realm1',
            '--openid-client-id', 'mistral',
            '--username', 'user1',
            '--password', 'pass1',
            '--os-target-auth-url', target_url,
            '--os-target-username', 'cloud_user',
            '--os-target-password', 'cloud_pass',
            '--os-target-project-name', 'cloud_project',
            'workflow', 'list'
        )

        self.assertEqual(0, rc)

        headers = self.requests_mock.last_request.headers

        self.assertEqual('kc-token', headers['X-Auth-Token'])
        self.assertEqual('target-token', headers['X-Target-Auth-Token'])
        self.assertEqual(target_url, headers['X-Target-Auth-Uri'])
        self.assertEqual('cloud_project_id', headers['X-Target-Project-Id'])
        self.assertEqual('cloud_user_id', headers['X-Target-User-Id'])
