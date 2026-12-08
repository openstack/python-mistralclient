Using Mistral without Keystone: mistral-standalone
==================================================

The OpenStack client (``openstack workflow ...``) is the command-line client
for Mistral deployed in an OpenStack cloud. When Mistral runs on its own,
without Keystone, use ``mistral-standalone`` instead. It offers the same
commands, with the same names, as the OpenStack client plugin:

.. code-block:: console

    $ mistral-standalone --url http://mistral.example.com:8989/v2 workflow list
    $ mistral-standalone workflow execution create my_workflow '{"x": 1}'
    $ mistral-standalone help workflow execution create

Options can be given on the command line or as environment variables. A
command line option takes precedence over its environment variable. The
boolean variables (``MISTRAL_INSECURE`` and ``OS_TARGET_INSECURE``) are true
when set to ``1``, ``true`` or ``yes``. Run ``mistral-standalone --help`` to
list the options.

Mistral API options
-------------------

``--url <url>`` (``MISTRAL_URL``, or ``OS_MISTRAL_URL``)
    URL of the Mistral API, including its version. Defaults to
    ``http://localhost:8989/v2``.

``--insecure`` (``MISTRAL_INSECURE``)
    Do not verify the TLS certificate of the Mistral API. Use it only for
    tests, with a self-signed certificate for example. Off by default.

``--cacert <file>`` (``MISTRAL_CACERT``)
    CA certificate bundle used to verify the TLS certificate of the Mistral
    API, when it is not signed by a CA known to the system. Ignored with
    ``--insecure``.

``--profile <key>`` (``OS_PROFILE``)
    HMAC key used to trace the request with osprofiler. It must be one of the
    ``hmac_keys`` of the Mistral server. Tracing is off by default.

Authentication
--------------

``--auth-type <type>`` (``MISTRAL_AUTH_TYPE``)
    How to authenticate on the Mistral API. One of:

    ``none`` (default)
        No authentication, for a Mistral server with ``auth_enable = False``.

    ``token``
        Send a token obtained elsewhere as ``X-Auth-Token``. The token is
        given with ``--token``.

    ``keycloak-oidc``
        Get a token from a Keycloak server with OpenID Connect, using the
        Keycloak options below.

    For Mistral in an OpenStack cloud, with Keystone authentication, use the
    ``openstack`` command instead.

``--token <token>`` (``MISTRAL_AUTH_TOKEN``)
    Token sent as ``X-Auth-Token``. Required with ``--auth-type token``.

For example:

.. code-block:: console

    $ export MISTRAL_AUTH_TYPE=token
    $ export MISTRAL_AUTH_TOKEN=<token>
    $ mistral-standalone workflow list

Keycloak (OpenID Connect) options
---------------------------------

These options are used with ``--auth-type keycloak-oidc``. The client gets a
token from Keycloak with the OpenID Connect password grant, then sends it to
the Mistral API.

``--keycloak-url <url>`` (``KEYCLOAK_URL``)
    URL of the Keycloak server, for example
    ``https://keycloak.example.com:8443/auth``. Required.

``--keycloak-realm <realm>`` (``KEYCLOAK_REALM``)
    Keycloak realm in which the user and the client are defined. Required.

``--openid-client-id <id>`` (``OPENID_CLIENT_ID``)
    ID of the OpenID Connect client in the realm. Required.

``--openid-client-secret <secret>`` (``OPENID_CLIENT_SECRET``)
    Secret of the OpenID Connect client. Needed only for a confidential
    client.

``--username <name>`` (``MISTRAL_USERNAME``)
    Name of the Keycloak user. Required.

``--password <password>`` (``MISTRAL_PASSWORD``)
    Password of the Keycloak user. Required.

For example:

.. code-block:: console

    $ export MISTRAL_AUTH_TYPE=keycloak-oidc
    $ export KEYCLOAK_URL=https://keycloak.example.com:8443/auth
    $ export KEYCLOAK_REALM=my_realm
    $ export OPENID_CLIENT_ID=mistral
    $ export OPENID_CLIENT_SECRET=<secret>
    $ export MISTRAL_USERNAME=admin
    $ export MISTRAL_PASSWORD=<password>
    $ mistral-standalone workflow list

Running OpenStack actions on a target cloud
-------------------------------------------

A Mistral server without Keystone can still run OpenStack actions on a cloud
given by the target cloud options. The client authenticates on the Keystone
of that cloud and sends the token, the project and the user it gets to
Mistral in ``X-Target-*`` headers, which Mistral uses to run the actions.
This is independent of the authentication on the Mistral API: the target
cloud options work with all the auth types, ``keycloak-oidc`` included.

``--os-target-auth-url <url>`` (``OS_TARGET_AUTH_URL``)
    Keystone URL of the target cloud. The client authenticates on the target
    cloud only when it is given.

``--os-target-username <name>`` (``OS_TARGET_USERNAME``)
    User name on the target cloud.

``--os-target-password <password>`` (``OS_TARGET_PASSWORD``)
    Password of the user on the target cloud.

``--os-target-token <token>`` (``OS_TARGET_AUTH_TOKEN``)
    Token for the target cloud, instead of a user name and a password.

``--os-target-project-name <name>`` (``OS_TARGET_PROJECT_NAME``)
    Name of the project on the target cloud.

``--os-target-project-id <id>`` (``OS_TARGET_PROJECT_ID``)
    ID of the project on the target cloud, instead of its name.

``--os-target-user-domain-name <name>`` (``OS_TARGET_USER_DOMAIN_NAME``)
    Domain name of the user on the target cloud.

``--os-target-user-domain-id <id>`` (``OS_TARGET_USER_DOMAIN_ID``)
    Domain ID of the user on the target cloud. Defaults to ``default`` when
    no user domain name or ID is given.

``--os-target-project-domain-name <name>`` (``OS_TARGET_PROJECT_DOMAIN_NAME``)
    Domain name of the project on the target cloud.

``--os-target-project-domain-id <id>`` (``OS_TARGET_PROJECT_DOMAIN_ID``)
    Domain ID of the project on the target cloud. Defaults to ``default``
    when no project domain name or ID is given.

``--os-target-region-name <name>`` (``OS_TARGET_REGION_NAME``)
    Region of the target cloud.

``--os-target-cacert <file>`` (``OS_TARGET_CACERT``)
    CA certificate bundle used to verify the TLS certificate of the target
    cloud.

``--os-target-insecure`` (``OS_TARGET_INSECURE``)
    Do not verify the TLS certificate of the target cloud. Off by default.

For example, to list the Nova servers of another cloud:

.. code-block:: console

    $ mistral-standalone \
        --os-target-auth-url http://keystone2.example.com:5000/v3 \
        --os-target-username testuser \
        --os-target-project-name testproject \
        --os-target-password secret \
        action execution run nova.servers_list
