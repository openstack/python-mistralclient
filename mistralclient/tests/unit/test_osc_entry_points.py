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

from oslotest import base

from mistralclient import shell

OSC_GROUP = 'openstack.workflow_engine.v2'


def _osc_entry_points():
    return metadata.entry_points(group=OSC_GROUP)


class TestOSCEntryPoints(base.BaseTestCase):

    def test_entry_points_load(self):
        for ep in _osc_entry_points():
            self.assertIsNotNone(ep.load(), ep.name)

    def test_legacy_commands_are_available_in_osc(self):
        osc_classes = {ep.load() for ep in _osc_entry_points()}

        missing = sorted(
            name
            for name, cls in shell.MistralShell._get_commands_v2().items()
            if cls is not shell.BashCompletionCommand
            and cls not in osc_classes
        )

        self.assertEqual([], missing)

    def test_sub_execution_and_validate_commands(self):
        names = {ep.name for ep in _osc_entry_points()}

        for name in ('workflow_execution_sub-execution_list',
                     'task_execution_sub-execution_list',
                     'action_definition_validate'):
            self.assertIn(name, names)
