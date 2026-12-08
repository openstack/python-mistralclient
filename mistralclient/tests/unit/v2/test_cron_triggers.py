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

from mistralclient.tests.unit.v2 import base

TRIGGER = {
    'name': 'my_trigger',
    'workflow_name': 'flow1',
    'pattern': '* * * * *',
    'scope': 'public',
}

URL_TEMPLATE = '/cron_triggers'


class TestCronTriggersV2(base.BaseClientV2Test):

    def setUp(self):
        super(TestCronTriggersV2, self).setUp()

        self.cron_triggers = self._client.cron_triggers

    def test_create_with_scope(self):
        self.requests_mock.post(self.TEST_URL + URL_TEMPLATE,
                                status_code=201, json=TRIGGER)

        self.cron_triggers.create('my_trigger', 'flow1',
                                  pattern='* * * * *', scope='public')

        self.assertEqual(
            'public',
            self.requests_mock.last_request.json()['scope']
        )

    def test_create_without_scope(self):
        self.requests_mock.post(self.TEST_URL + URL_TEMPLATE,
                                status_code=201, json=TRIGGER)

        self.cron_triggers.create('my_trigger', 'flow1', pattern='* * * * *')

        self.assertNotIn('scope', self.requests_mock.last_request.json())
