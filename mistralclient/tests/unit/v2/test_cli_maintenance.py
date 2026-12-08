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

from unittest import mock

from mistralclient.api.v2 import maintenance
from mistralclient.commands.v2 import maintenance as maintenance_cmd
from mistralclient.tests.unit import base

PAUSED = maintenance.Maintenance(mock, {'status': 'PAUSED'})
RUNNING = maintenance.Maintenance(mock, {'status': 'RUNNING'})


class TestCLIMaintenanceV2(base.BaseCommandTest):

    def test_show(self):
        self.client.maintenance.get.return_value = RUNNING

        result = self.call(maintenance_cmd.Get)

        self.assertEqual((('Status',), ('RUNNING',)), result)

    def test_set(self):
        self.client.maintenance.set.return_value = PAUSED

        result = self.call(maintenance_cmd.Set,
                           app_args=['--status', 'PAUSED'])

        self.client.maintenance.set.assert_called_once_with('PAUSED')
        self.assertEqual((('Status',), ('PAUSED',)), result)

    @mock.patch('sys.stderr')
    def test_set_invalid_status(self, mock_stderr):
        self.assertRaises(SystemExit, self.call, maintenance_cmd.Set,
                          app_args=['--status', 'PAUSING'])
        self.assertFalse(self.client.maintenance.set.called)
