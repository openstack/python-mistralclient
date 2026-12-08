# Copyright 2014 - Mirantis, Inc.
# Copyright 2015 - StackStorm, Inc.
# Copyright 2020 - Nokia Software.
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
from oslo_utils import uuidutils

from mistralclient.api import base


class Execution(base.Resource):
    resource_name = 'Execution'


class ExecutionManager(base.ResourceManager):
    resource_class = Execution

    def create(self, wf_identifier='', namespace='',
               workflow_input=None, description='', source_execution_id=None,
               execution_id=None, **params):
        """Create a workflow execution.

        :param wf_identifier: Name or UUID of the workflow to run. Optional
            if source_execution_id is given.
        :param namespace: Namespace of the workflow.
        :param workflow_input: Workflow input, as a dict or a JSON string.
        :param description: Description of the execution.
        :param source_execution_id: UUID of an execution to copy the
            workflow, input and params from.
        :param execution_id: Optional UUID to give to the new execution. If
            an execution with this ID already exists, the API returns it
            instead of starting a new one, which makes retries safe.
        :param params: Other keyword arguments, sent as the execution
            params (for example env or task_name).
        """
        self._ensure_not_empty(
            workflow_identifier=wf_identifier or source_execution_id
        )

        data = {'description': description}

        if execution_id:
            if not uuidutils.is_uuid_like(execution_id):
                raise base.APIException(
                    400,
                    'Execution ID must be a UUID: %s' % execution_id
                )

            data['id'] = execution_id

        if uuidutils.is_uuid_like(source_execution_id):
            data.update({'source_execution_id': source_execution_id})

        if wf_identifier:
            if uuidutils.is_uuid_like(wf_identifier):
                data.update({'workflow_id': wf_identifier})
            else:
                data.update({'workflow_name': wf_identifier})

        if namespace:
            data.update({'workflow_namespace': namespace})

        if workflow_input:
            if isinstance(workflow_input, str):
                data.update({'input': workflow_input})
            else:
                data.update({'input': jsonutils.dumps(workflow_input)})

        if params:
            data.update({'params': jsonutils.dumps(params)})

        return self._create('/executions', data)

    def update(self, id, state, description=None, env=None):
        data = {}

        if state:
            data['state'] = state

        if description:
            data['description'] = description

        if env:
            data['params'] = {'env': env}

        return self._update('/executions/%s' % id, data)

    def list(self, task=None, marker='', limit=None, sort_keys='',
             sort_dirs='', fields='', **filters):
        if task:
            filters['task_execution_id'] = task

        # for backwards compatibility
        if 'nulls' in filters and not filters['nulls']:
            filters.pop('nulls')

        query_string = self._build_query_params(
            marker=marker,
            limit=limit,
            sort_keys=sort_keys,
            sort_dirs=sort_dirs,
            fields=fields,
            filters=filters
        )

        return self._list(
            '/executions%s' % query_string,
            response_key='executions',
        )

    def get(self, id):
        self._ensure_not_empty(id=id)

        return self._get('/executions/%s' % id)

    def get_ex_sub_executions(self, id, errors_only='', max_depth=-1,
                              include_output=False):
        ex_sub_execs_path = '/executions/%s/executions%s'
        params = '?max_depth=%s&errors_only=%s' % (max_depth, errors_only)

        if include_output:
            params += '&include_output=True'

        return self._list(
            ex_sub_execs_path % (id, params),
            response_key='executions'
        )

    def delete(self, id, force=None):
        self._ensure_not_empty(id=id)

        query_params = {}

        if force:
            query_params['force'] = True

        query_string = self._build_query_params(filters=query_params)

        self._delete('/executions/%s%s' % (id, query_string))

    def get_report(self, id, errors_only=True, max_depth=None,
                   statistics_only=False):
        self._ensure_not_empty(id=id)

        query_params = {}

        if errors_only:
            query_params['errors_only'] = True

        if statistics_only:
            query_params['statistics_only'] = True

        if max_depth is not None:
            query_params['max_depth'] = max_depth

        query_string = self._build_query_params(filters=query_params)

        resp = self.http_client.get(
            '/executions/%s/report%s' % (id, query_string)
        )

        return resp.json()
