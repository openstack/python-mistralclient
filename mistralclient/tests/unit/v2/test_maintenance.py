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

from mistralclient.api import base as api_base
from mistralclient.api.v2 import client
from mistralclient.api.v2 import maintenance
from mistralclient.tests.unit import base

ROOT_URL = 'http://mistral.example.com:8989'


class TestMaintenanceRootUrl(base.BaseClientTest):

    def test_root_url(self):
        for url in (ROOT_URL + '/v2', ROOT_URL + '/v2/', ROOT_URL):
            self.assertEqual(ROOT_URL, maintenance._root_url(url))

    def test_root_url_with_path_prefix(self):
        self.assertEqual(
            'https://cloud.example.com/workflow',
            maintenance._root_url('https://cloud.example.com/workflow/v2')
        )


class TestMaintenanceV2(base.BaseClientTest):

    def setUp(self):
        super(TestMaintenanceV2, self).setUp()

        self.maintenance = client.Client(
            mistral_url=ROOT_URL + '/v2'
        ).maintenance

    def test_get(self):
        self.requests_mock.get(ROOT_URL + '/maintenance',
                               json={'status': 'RUNNING'})

        result = self.maintenance.get()

        self.assertEqual('RUNNING', result.status)

    def test_set(self):
        self.requests_mock.put(ROOT_URL + '/maintenance',
                               json={'status': 'PAUSED'})

        result = self.maintenance.set('PAUSED')

        self.assertEqual('PAUSED', result.status)
        self.assertEqual(
            {'status': 'PAUSED'},
            self.requests_mock.last_request.json()
        )

    def test_set_invalid_status(self):
        self.assertRaises(api_base.APIException, self.maintenance.set,
                          'PAUSING')
        self.assertFalse(self.requests_mock.called)

    def test_other_managers_keep_v2_url(self):
        self.requests_mock.get(ROOT_URL + '/v2/workflows',
                               json={'workflows': []})
        mistral = client.Client(mistral_url=ROOT_URL + '/v2')

        mistral.maintenance  # noqa
        mistral.workflows.list()

        self.assertEqual(ROOT_URL + '/v2/workflows',
                         self.requests_mock.last_request.url)
