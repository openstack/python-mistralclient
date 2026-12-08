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

"""Command-line interface for Mistral deployed without Keystone.

The OpenStack client is the CLI for Mistral in an OpenStack cloud. This
one is for Mistral running on its own: with authentication disabled, with
a pre-issued token, or behind Keycloak (OpenID Connect). It offers the same
commands as the OpenStack client plugin, with the same names, because it
loads them from the same entry points.
"""

import os
import sys

from cliff import app
from cliff import commandmanager
import requests

import mistralclient
from mistralclient.api.v2 import client as mistral_client
from mistralclient.auth import keystone

COMMANDS_NAMESPACE = 'openstack.workflow_engine.v2'

AUTH_NONE = 'none'
AUTH_TOKEN = 'token'
AUTH_KEYCLOAK = 'keycloak-oidc'
AUTH_TYPES = (AUTH_NONE, AUTH_TOKEN, AUTH_KEYCLOAK)

DEFAULT_URL = 'http://localhost:8989/v2'

TARGET_OPTIONS = (
    # (option suffix, dest, client argument, environment variable, help)
    ('auth-url', 'target_auth_url', 'target_auth_url',
     'OS_TARGET_AUTH_URL', 'Keystone URL of the target cloud.'),
    ('username', 'target_username', 'target_username',
     'OS_TARGET_USERNAME', 'User name on the target cloud.'),
    ('password', 'target_password', 'target_api_key',
     'OS_TARGET_PASSWORD', 'Password on the target cloud.'),
    ('project-name', 'target_project_name', 'target_project_name',
     'OS_TARGET_PROJECT_NAME', 'Project name on the target cloud.'),
    ('project-id', 'target_project_id', 'target_project_id',
     'OS_TARGET_PROJECT_ID', 'Project ID on the target cloud.'),
    ('token', 'target_token', 'target_auth_token',
     'OS_TARGET_AUTH_TOKEN', 'Token for the target cloud.'),
    ('user-domain-name', 'target_user_domain_name',
     'target_user_domain_name', 'OS_TARGET_USER_DOMAIN_NAME',
     'User domain name on the target cloud.'),
    ('user-domain-id', 'target_user_domain_id', 'target_user_domain_id',
     'OS_TARGET_USER_DOMAIN_ID', 'User domain ID on the target cloud.'),
    ('project-domain-name', 'target_project_domain_name',
     'target_project_domain_name', 'OS_TARGET_PROJECT_DOMAIN_NAME',
     'Project domain name on the target cloud.'),
    ('project-domain-id', 'target_project_domain_id',
     'target_project_domain_id', 'OS_TARGET_PROJECT_DOMAIN_ID',
     'Project domain ID on the target cloud.'),
    ('region-name', 'target_region_name', 'target_region_name',
     'OS_TARGET_REGION_NAME', 'Region name of the target cloud.'),
    ('cacert', 'target_cacert', 'target_cacert',
     'OS_TARGET_CACERT', 'CA certificate bundle of the target cloud.'),
)


def env(*names, **kwargs):
    """Return the first environment variable set, or kwargs['default']."""
    for name in names:
        value = os.environ.get(name)

        if value:
            return value

    return kwargs.get('default', '')


class ClientManager(object):
    """Give commands the client the way the OpenStack client does.

    Commands use self.app.client_manager.workflow_engine. The client is
    only created on first use, so that "help" works without a server.
    """

    def __init__(self, create_client):
        self._create_client = create_client
        self._client = None

    @property
    def workflow_engine(self):
        if self._client is None:
            self._client = self._create_client()

        return self._client


class MistralStandaloneShell(app.App):

    def __init__(self):
        super(MistralStandaloneShell, self).__init__(
            description=__doc__.strip().splitlines()[0],
            version=mistralclient.__version__,
            command_manager=commandmanager.CommandManager(COMMANDS_NAMESPACE),
            deferred_help=True,
        )

        self.client_manager = ClientManager(self.create_client)

    def build_option_parser(self, description, version, argparse_kwargs=None):
        parser = super(MistralStandaloneShell, self).build_option_parser(
            description,
            version,
            argparse_kwargs
        )

        parser.add_argument(
            '--url',
            dest='url',
            default=env('MISTRAL_URL', 'OS_MISTRAL_URL', default=DEFAULT_URL),
            help='Mistral API URL, default: %s '
                 '(Env: MISTRAL_URL)' % DEFAULT_URL
        )
        parser.add_argument(
            '--auth-type',
            dest='auth_type',
            default=env('MISTRAL_AUTH_TYPE', default=AUTH_NONE),
            help='Authentication type, one of: %s. Default: %s '
                 '(Env: MISTRAL_AUTH_TYPE)' % (', '.join(AUTH_TYPES),
                                               AUTH_NONE)
        )
        parser.add_argument(
            '--token',
            dest='token',
            default=env('MISTRAL_AUTH_TOKEN'),
            help='Token sent as X-Auth-Token with the "token" auth type '
                 '(Env: MISTRAL_AUTH_TOKEN)'
        )
        parser.add_argument(
            '--insecure',
            dest='insecure',
            action='store_true',
            default=env('MISTRAL_INSECURE', default='').lower() in
            ('1', 'true', 'yes'),
            help='Do not verify the TLS certificate of the Mistral API '
                 '(Env: MISTRAL_INSECURE)'
        )
        parser.add_argument(
            '--cacert',
            dest='cacert',
            default=env('MISTRAL_CACERT'),
            help='CA certificate bundle to verify the Mistral API '
                 '(Env: MISTRAL_CACERT)'
        )
        parser.add_argument(
            '--profile',
            dest='profile',
            default=env('OS_PROFILE'),
            help='HMAC key to trace the request with osprofiler '
                 '(Env: OS_PROFILE)'
        )

        keycloak = parser.add_argument_group(
            'Keycloak (OpenID Connect) authentication',
            'Used with --auth-type %s.' % AUTH_KEYCLOAK
        )
        keycloak.add_argument(
            '--keycloak-url',
            dest='keycloak_url',
            default=env('KEYCLOAK_URL'),
            help='Keycloak server URL, e.g. https://keycloak:8443/auth '
                 '(Env: KEYCLOAK_URL)'
        )
        keycloak.add_argument(
            '--keycloak-realm',
            dest='keycloak_realm',
            default=env('KEYCLOAK_REALM'),
            help='Keycloak realm (Env: KEYCLOAK_REALM)'
        )
        keycloak.add_argument(
            '--openid-client-id',
            dest='client_id',
            default=env('OPENID_CLIENT_ID'),
            help='OpenID Connect client ID (Env: OPENID_CLIENT_ID)'
        )
        keycloak.add_argument(
            '--openid-client-secret',
            dest='client_secret',
            default=env('OPENID_CLIENT_SECRET'),
            help='OpenID Connect client secret (Env: OPENID_CLIENT_SECRET)'
        )
        keycloak.add_argument(
            '--username',
            dest='username',
            default=env('MISTRAL_USERNAME'),
            help='User name (Env: MISTRAL_USERNAME)'
        )
        keycloak.add_argument(
            '--password',
            dest='password',
            default=env('MISTRAL_PASSWORD'),
            help='Password (Env: MISTRAL_PASSWORD)'
        )

        target = parser.add_argument_group(
            'Target cloud',
            'OpenStack cloud on which the OpenStack actions of the workflow '
            'run, when it is not the one Mistral is deployed in.'
        )

        for suffix, dest, _, env_name, help_text in TARGET_OPTIONS:
            target.add_argument(
                '--os-target-%s' % suffix,
                dest=dest,
                default=env(env_name),
                help='%s (Env: %s)' % (help_text, env_name)
            )

        target.add_argument(
            '--os-target-insecure',
            dest='target_insecure',
            action='store_true',
            default=env('OS_TARGET_INSECURE', default='').lower() in
            ('1', 'true', 'yes'),
            help='Do not verify the TLS certificate of the target cloud '
                 '(Env: OS_TARGET_INSECURE)'
        )

        return parser

    def _target_kwargs(self):
        kwargs = {}

        for _, dest, client_arg, _, _ in TARGET_OPTIONS:
            value = getattr(self.options, dest)

            if value:
                kwargs[client_arg] = value

        if not kwargs:
            return {}

        if self.options.target_insecure:
            kwargs['target_insecure'] = True

        # Same defaults as the Keystone plugin of the deprecated shell.
        if not (kwargs.get('target_user_domain_id') or
                kwargs.get('target_user_domain_name')):
            kwargs['target_user_domain_id'] = 'default'

        if not (kwargs.get('target_project_domain_id') or
                kwargs.get('target_project_domain_name')):
            kwargs['target_project_domain_id'] = 'default'

        return kwargs

    def client_kwargs(self):
        """Return the arguments to build the Mistral client with."""
        auth_type = self.options.auth_type

        if auth_type not in AUTH_TYPES:
            raise ValueError(
                'Unsupported auth type "%s", use one of: %s. For Mistral '
                'in an OpenStack cloud, use the "openstack" command.'
                % (auth_type, ', '.join(AUTH_TYPES))
            )

        kwargs = {
            'mistral_url': self.options.url,
            'insecure': self.options.insecure,
        }

        if self.options.cacert:
            kwargs['cacert'] = self.options.cacert

        if self.options.profile:
            kwargs['profile'] = self.options.profile

        target_kwargs = self._target_kwargs()

        if auth_type == AUTH_KEYCLOAK:
            missing = [
                option for option, value in (
                    ('--keycloak-url', self.options.keycloak_url),
                    ('--keycloak-realm', self.options.keycloak_realm),
                    ('--openid-client-id', self.options.client_id),
                    ('--username', self.options.username),
                    ('--password', self.options.password),
                ) if not value
            ]

            if missing:
                raise ValueError(
                    'Missing options for --auth-type %s: %s'
                    % (AUTH_KEYCLOAK, ', '.join(missing))
                )

            kwargs.update(
                auth_type=AUTH_KEYCLOAK,
                auth_url=self.options.keycloak_url,
                project_name=self.options.keycloak_realm,
                client_id=self.options.client_id,
                client_secret=self.options.client_secret,
                username=self.options.username,
                api_key=self.options.password,
            )
            kwargs.update(target_kwargs)

            return kwargs

        if auth_type == AUTH_TOKEN:
            if not self.options.token:
                raise ValueError(
                    '--auth-type %s needs --token.' % AUTH_TOKEN
                )

            kwargs['auth_token'] = self.options.token

        # A plain requests session makes the client send the token as is,
        # and limits the Keystone plugin to the target cloud, if any.
        kwargs['session'] = requests.Session()
        kwargs['auth_type'] = 'keystone'
        kwargs.update(target_kwargs)

        return kwargs

    @staticmethod
    def _authenticate_target(kwargs):
        """Get a token on the target cloud, for --auth-type keycloak-oidc.

        With the other auth types, the client authenticates on the target
        cloud with its Keystone plugin. With Keycloak it uses the Keycloak
        plugin instead, which knows nothing of the target cloud, so do the
        same Keystone authentication here. Only the target_* arguments are
        given, so the plugin only authenticates on the target cloud.
        """
        target_req = {
            key: value for key, value in kwargs.items()
            if key.startswith('target_')
        }

        return keystone.KeystoneAuthHandler().authenticate(target_req)

    def create_client(self):
        kwargs = self.client_kwargs()

        if (kwargs['auth_type'] == AUTH_KEYCLOAK and
                kwargs.get('target_auth_url')):
            kwargs.update(self._authenticate_target(kwargs))

        return mistral_client.Client(**kwargs)


def main(argv=sys.argv[1:]):
    return MistralStandaloneShell().run(argv)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
