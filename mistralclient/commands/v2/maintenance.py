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

from osc_lib.command import command

from mistralclient.api.v2 import maintenance


def _format(result):
    return ('Status',), (result.status,)


class Get(command.ShowOne):
    """Show the maintenance status of the workflow engine (admin only)."""

    def take_action(self, parsed_args):
        mistral_client = self.app.client_manager.workflow_engine

        return _format(mistral_client.maintenance.get())


class Set(command.ShowOne):
    """Set the maintenance status of the workflow engine (admin only).

    PAUSED pauses all running workflow executions of all projects and waits
    for their running tasks to finish: the status is PAUSING until they are
    done. RUNNING resumes the executions.
    """

    def get_parser(self, prog_name):
        parser = super(Set, self).get_parser(prog_name)

        parser.add_argument(
            '--status',
            required=True,
            choices=maintenance.SETTABLE_STATUSES,
            help='New maintenance status.'
        )

        return parser

    def take_action(self, parsed_args):
        mistral_client = self.app.client_manager.workflow_engine

        return _format(mistral_client.maintenance.set(parsed_args.status))
