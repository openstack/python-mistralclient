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

import argparse
import os
from unittest import mock

from openstack.config import loader
from oslotest import base

from mistralclient.osc import plugin
from mistralclient import target

URL = 'http://mistral.example.com:8989/v2'


class TestOSCPlugin(base.BaseTestCase):

    def setUp(self):
        super(TestOSCPlugin, self).setUp()

        env = {k: v for k, v in os.environ.items()
               if k not in target.ENV_VARS}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _config(self, *argv):
        parser = argparse.ArgumentParser()
        plugin.build_option_parser(parser)
        options = parser.parse_args(argv)

        cloud = loader.OpenStackConfig(
            load_yaml_config=False,
            load_envvars=False
        ).get_one(argparse=options, validate=False)

        return cloud.config

    def _make_client(self, config):
        instance = mock.Mock()
        instance._api_version = {plugin.API_NAME: '2'}
        instance._cacert = None
        instance._cli_options.config = config
        instance.get_endpoint_for_service_type.return_value = URL

        client_class = mock.Mock()

        with mock.patch.object(plugin.utils, 'get_client_class',
                               return_value=client_class):
            plugin.make_client(instance)

        return client_class.call_args.kwargs

    def test_target_options(self):
        kwargs = self._make_client(self._config(
            '--os-target-auth-url', 'https://keystone2/v3',
            '--os-target-username', 'cloud_user',
            '--os-target-password', 'cloud_pass',
            '--os-target-project-name', 'cloud_project',
            '--os-target-insecure',
        ))

        self.assertEqual(URL, kwargs['mistral_url'])
        self.assertEqual('https://keystone2/v3', kwargs['target_auth_url'])
        self.assertEqual('cloud_user', kwargs['target_username'])
        self.assertEqual('cloud_pass', kwargs['target_api_key'])
        self.assertEqual('cloud_project', kwargs['target_project_name'])
        self.assertTrue(kwargs['target_insecure'])
        self.assertEqual('default', kwargs['target_user_domain_id'])
        self.assertEqual('default', kwargs['target_project_domain_id'])

    def test_target_options_from_env(self):
        with mock.patch.dict(os.environ, {
            'OS_TARGET_AUTH_URL': 'https://keystone2/v3',
            'OS_TARGET_AUTH_TOKEN': 'cloud_token',
        }):
            config = self._config()

        kwargs = self._make_client(config)

        self.assertEqual('https://keystone2/v3', kwargs['target_auth_url'])
        self.assertEqual('cloud_token', kwargs['target_auth_token'])

    def test_no_target_options_by_default(self):
        kwargs = self._make_client(self._config())

        self.assertFalse([k for k in kwargs if k.startswith('target_')])
