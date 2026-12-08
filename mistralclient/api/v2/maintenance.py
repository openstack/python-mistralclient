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

import copy

from mistralclient.api import base

# Maintenance statuses that can be set. PAUSING is only an intermediate
# status reported while running executions are being paused.
SETTABLE_STATUSES = ('PAUSED', 'RUNNING')


class Maintenance(base.Resource):
    resource_name = 'Maintenance'


def _root_url(api_url):
    """Return the root URL of the Mistral API from its v2 URL."""
    url = api_url.rstrip('/')

    if url.endswith('/v2'):
        url = url[:-len('/v2')]

    return url


class MaintenanceManager(base.ResourceManager):
    """Cluster maintenance mode (admin only).

    Unlike the other resources, /maintenance is served at the root of the
    API, not under /v2, so requests go through a copy of the HTTP client
    whose base URL is the root URL.
    """

    resource_class = Maintenance

    def __init__(self, http_client, enforce_raw_definitions=False):
        root_client = copy.copy(http_client)
        root_client.base_url = _root_url(http_client.base_url)

        super(MaintenanceManager, self).__init__(
            root_client,
            enforce_raw_definitions
        )

    def get(self):
        return self._get('/maintenance')

    def set(self, status):
        """Set the maintenance status.

        PAUSED pauses all running workflow executions of all projects and
        waits for their running tasks to finish. RUNNING resumes them.
        """
        if status not in SETTABLE_STATUSES:
            raise base.APIException(
                400,
                'Maintenance status must be one of: %s'
                % ', '.join(SETTABLE_STATUSES)
            )

        return self._update('/maintenance', {'status': status})
