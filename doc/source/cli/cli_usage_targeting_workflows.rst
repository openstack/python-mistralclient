Using Mistral to execute Workflows on an arbitrary cloud
========================================================

Mistral can run the OpenStack actions of a workflow on another OpenStack
cloud than the one it is deployed in, without additional configuration on
the Mistral server side.

The target cloud is given with the ``--os-target-*`` options of the
``openstack`` command, or the ``OS_TARGET_*`` variables. The usual ``OS_*``
options still authenticate you to Mistral. For example, to return the nova
server list of another cloud:

.. code-block:: shell

    $ openstack \
        --os-target-auth-url=http://keystone2.example.com:5000/v3 \
        --os-target-username=testuser \
        --os-target-project-name=testproject \
        --os-target-password="MistralRuleZ" \
        action execution run nova.servers_list

The same with environment variables:

.. code-block:: shell

    $ export OS_TARGET_AUTH_URL=http://keystone2.example.com:5000/v3
    $ export OS_TARGET_USERNAME=testuser
    $ export OS_TARGET_PROJECT_NAME=testproject
    $ export OS_TARGET_PASSWORD="MistralRuleZ"
    $ export OS_TARGET_REGION_NAME=region
    $ openstack action execution run nova.servers_list

Run ``openstack --help`` for the full list of ``--os-target-*`` options.
``mistral-standalone`` has the same ones, for Mistral deployed without
Keystone, see :doc:`cli_usage_standalone`.

Note on the --os-target-cacert option
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The ``--os-target-cacert`` option sets a CA certificate for TLS
communication with the Keystone service of the target cloud. The CA
certificate file is **NOT** transferred to the Mistral server. It is the
responsibility of the user to ensure that the certificate is accessible for
the Mistral executor and that TLS communication is possible with the target
cloud. For testing purposes, use the ``--os-target-insecure`` option.
