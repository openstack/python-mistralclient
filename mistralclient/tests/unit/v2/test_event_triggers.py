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

from oslo_serialization import jsonutils

from mistralclient.api import base as api_base
from mistralclient.tests.unit.v2 import base

TRIGGER = {
    'id': '456',
    'name': 'my_trigger',
    'workflow_id': '123e4567-e89b-12d3-a456-426655440000',
    'workflow_input': {},
    'workflow_params': {},
    'exchange': 'dummy_exchange',
    'topic': 'dummy_topic',
    'event': 'event.dummy',
}

URL_TEMPLATE = '/event_triggers'
URL_TEMPLATE_ID = '/event_triggers/%s'


class TestEventTriggersV2(base.BaseClientV2Test):

    def setUp(self):
        super(TestEventTriggersV2, self).setUp()

        self.event_triggers = self._client.event_triggers

    def test_create_with_scope(self):
        self.requests_mock.post(self.TEST_URL + URL_TEMPLATE,
                                status_code=201, json=TRIGGER)

        self.event_triggers.create(
            TRIGGER['name'], TRIGGER['workflow_id'], TRIGGER['exchange'],
            TRIGGER['topic'], TRIGGER['event'], scope='public'
        )

        self.assertEqual(
            'public',
            self.requests_mock.last_request.json()['scope']
        )

    def test_update_scope(self):
        self.requests_mock.put(
            self.TEST_URL + URL_TEMPLATE_ID % TRIGGER['id'],
            json=TRIGGER
        )

        self.event_triggers.update(TRIGGER['id'], scope='private')

        self.assertEqual(
            {'scope': 'private'},
            self.requests_mock.last_request.json()
        )

    def test_update(self):
        self.requests_mock.put(
            self.TEST_URL + URL_TEMPLATE_ID % TRIGGER['id'],
            json=TRIGGER
        )

        trigger = self.event_triggers.update(
            TRIGGER['id'],
            name='new_name',
            workflow_input={'a': 1},
            workflow_params={'env': {}}
        )

        self.assertEqual(TRIGGER['id'], trigger.id)
        self.assertEqual(
            {
                'name': 'new_name',
                'workflow_input': jsonutils.dumps({'a': 1}),
                'workflow_params': jsonutils.dumps({'env': {}}),
            },
            self.requests_mock.last_request.json()
        )

    def test_update_only_sends_given_fields(self):
        self.requests_mock.put(
            self.TEST_URL + URL_TEMPLATE_ID % TRIGGER['id'],
            json=TRIGGER
        )

        self.event_triggers.update(
            TRIGGER['id'],
            workflow_id='223e4567-e89b-12d3-a456-426655440000'
        )

        self.assertEqual(
            {'workflow_id': '223e4567-e89b-12d3-a456-426655440000'},
            self.requests_mock.last_request.json()
        )

    def test_update_sends_empty_values(self):
        self.requests_mock.put(
            self.TEST_URL + URL_TEMPLATE_ID % TRIGGER['id'],
            json=TRIGGER
        )

        self.event_triggers.update(TRIGGER['id'], name='', workflow_input={})

        self.assertEqual(
            {'name': '', 'workflow_input': jsonutils.dumps({})},
            self.requests_mock.last_request.json()
        )

    def test_update_nothing(self):
        self.assertRaises(
            api_base.APIException,
            self.event_triggers.update,
            TRIGGER['id']
        )
        self.assertFalse(self.requests_mock.called)
