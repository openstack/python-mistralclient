# Copyright 2014 - Mirantis, Inc.
# Copyright 2020 Nokia Software.
#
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

from mistralclient.api import base


class ActionExecution(base.Resource):
    resource_name = 'ActionExecution'


class ActionExecutionManager(base.ResourceManager):
    resource_class = ActionExecution

    def create(self, name, input=None, namespace='', description=None,
               **params):
        self._ensure_not_empty(name=name)

        data = {'name': name}

        if description:
            data['description'] = description

        if input:
            data['input'] = jsonutils.dumps(input)

        if params:
            data['params'] = jsonutils.dumps(params)

        if namespace:
            data['workflow_namespace'] = namespace

        return self._create(
            '/action_executions',
            data,
            dump_json=True
        )

    def update(self, id, state=None, output=None):
        self._ensure_not_empty(id=id)

        # The API refuses an update without a state, even to set the output.
        if not state:
            raise base.APIException(
                400,
                "Please provide the state of the action execution."
            )

        data = {'state': state}

        if output is not None:
            # The API only accepts a JSON object (or a string holding one).
            if not isinstance(output, (dict, str)):
                raise base.APIException(
                    400,
                    "The output of an action execution must be a JSON "
                    "object, e.g. '{\"result\": 3}'."
                )

            data['output'] = output

        return self._update('/action_executions/%s' % id, data)

    def list(self, task_execution_id=None, limit=None, marker='', fields=None,
             sort_keys='', sort_dirs='', **filters):
        url = '/action_executions'

        if task_execution_id:
            url = '/tasks/%s/action_executions' % task_execution_id

        url += "%s"

        query_string = self._build_query_params(
            marker=marker,
            limit=limit,
            sort_keys=sort_keys,
            sort_dirs=sort_dirs,
            fields=fields,
            filters=filters
        )

        return self._list(url % query_string, response_key='action_executions')

    def get(self, id):
        self._ensure_not_empty(id=id)

        return self._get('/action_executions/%s' % id)

    def delete(self, id):
        self._ensure_not_empty(id=id)

        self._delete('/action_executions/%s' % id)
