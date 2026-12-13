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

"""Target cloud options, shared by the OpenStack client and
mistral-standalone."""

from osc_lib import utils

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

ENV_VARS = tuple(option[3] for option in TARGET_OPTIONS) + (
    'OS_TARGET_INSECURE',
)


def add_arguments(parser, description):
    """Add the --os-target-* options to parser, in their own group."""
    group = parser.add_argument_group('Target cloud', description)

    for suffix, dest, _, env_name, help_text in TARGET_OPTIONS:
        group.add_argument(
            '--os-target-%s' % suffix,
            dest=dest,
            default=utils.env(env_name),
            help='%s (Env: %s)' % (help_text, env_name)
        )

    group.add_argument(
        '--os-target-insecure',
        dest='target_insecure',
        action='store_true',
        default=utils.env('OS_TARGET_INSECURE', default='').lower() in
        ('1', 'true', 'yes'),
        help='Do not verify the TLS certificate of the target cloud '
             '(Env: OS_TARGET_INSECURE)'
    )


def client_kwargs(options):
    """Return the client arguments for the target options set in options.

    options maps the dest of each option to its value. An empty dict means
    no target cloud.
    """
    kwargs = {}

    for _, dest, client_arg, _, _ in TARGET_OPTIONS:
        value = options.get(dest)

        if value:
            kwargs[client_arg] = value

    if not kwargs:
        return {}

    if options.get('target_insecure'):
        kwargs['target_insecure'] = True

    # Same defaults as the Keystone plugin of the deprecated shell.
    if not (kwargs.get('target_user_domain_id') or
            kwargs.get('target_user_domain_name')):
        kwargs['target_user_domain_id'] = 'default'

    if not (kwargs.get('target_project_domain_id') or
            kwargs.get('target_project_domain_name')):
        kwargs['target_project_domain_id'] = 'default'

    return kwargs
