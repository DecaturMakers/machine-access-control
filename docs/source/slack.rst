.. _slack:

Slack Integration
=================

machine-access-control (MAC) offers a Slack integration for logging and control.

.. _slack.setup:

Setup
-----

To set up the Slack integration:

1. `Create a new Slack app <https://api.slack.com/apps?new_app=1&track=hello-world-bolt>`_

   1. Create your new app "from scratch".
   2. Set a meaningful name, such as ``machine-access-control`` and create the app in your Workspace.
   3. In the left menu, navigate to ``OAuth & Permissions``.
   4. In the "Scopes" pane, under "Bot Token Scopes", click "Add an OAuth Scope" and add scopes for ``app_mentions:read``, ``canvases:read``, ``canvases:write``, ``channels:read``, ``chat:write``, ``commands``, ``groups:read``, ``groups:write``, ``incoming-webhook``, ``users.profile:read``, and ``users:read``.

2. In your workspace, create a new private channel for admins to interact with MAC in, and MAC to post status updates to.
3. In the left menu, navigate to ``Install App``. Click on the button to install to your workspace. When prompted for a channel for the app to post in, select the private channel that you created in the previous step.
4. On the next screen, ``Installed App Settings``, copy the ``Bot User OAuth Token`` and set this as the ``SLACK_BOT_TOKEN`` environment variable for the MAC server.
5. Go back to the main settings for your app and navigate to ``Socket Mode`` under ``Settings`` on the left menu; toggle on ``Enable Socket Mode``. For ``Token Name``, enter ``socket-mode-token`` and click ``Generate``. Copy the generated token and set it as the ``SLACK_APP_TOKEN`` environment variable for the MAC server. If you need to retrieve this token later, it can be found in the ``App-Level Tokens`` pane of the ``Settings -> Basic Information`` page.
6. Go back to the main settings for your app and navigate to ``Basic Information`` under ``Settings`` on the left menu; in the ``App Credentials`` pane click ``Show`` in the ``Signing Secret`` box and then copy that value; set it as the ``SLACK_SIGNING_SECRET`` environment variable for the MAC server.
7. Go back to the main settings for your app and navigate to ``Event Subscriptions`` under ``Features`` on the left menu; click the toggle in the upper left of the panel to Enable Events; under ``Subscribe to bot events`` add a subscription for ``app_mention``.
8. Go back to the main settings for your app and navigate to ``Interactivity & Shortcuts`` under ``Features`` on the left menu; toggle ``Interactivity`` on. Because the app uses Socket Mode, no Request URL is required. This is needed so that submissions of the ``/oops-clear`` selection modal are delivered to the server.
9. Go back to the main settings for your app and navigate to ``Slash Commands`` under ``Features`` on the left menu; click ``Create New Command``. Set the ``Command`` to ``/oops-clear``, enter a short ``Short Description`` such as "Clear a machine's Oops/lockout", and an optional ``Usage Hint`` of ``[machine name]``. Save the command. (With Socket Mode enabled, no Request URL is needed.)
10. If Slack prompts you that the app needs to be reinstalled to apply the new ``commands`` scope and slash command, navigate back to ``Install App`` and reinstall it to your workspace.

.. _slack.configuration:

Configuration
-------------

1. Set :ref:`configuration.env-vars` as described in :ref:`slack.setup`, above.
2. If you don't already have one, create a private channel for the people who will be allowed to control MAC (i.e. clear Oopses and lock-out/unlock machines).
3. Invite your bot user to that channel by at-mentioning the bot username.
4. In that channel, click on the channel name to pull up the channel information tab, and copy the Channel ID (a string beginning with "C") from the bottom of that panel. Set this as the ``SLACK_CONTROL_CHANNEL_ID`` environment variable.
5. If you don't already have one, create a public channel for the bot to post Oops/maintenance notices in. Invite the bot to that channel via an at-mention. Get the Channel ID and set it as the ``SLACK_OOPS_CHANNEL_ID`` environment variable. Users in this channel will also be able to check machine status.


.. _slack.usage:

Usage
-----

The slack bot is controlled by mentioning its name (``@your-bot-name``) along with a command and optional arguments, in the ``SLACK_CONTROL_CHANNEL_ID`` channel (or, for the status command, any channel that the bot is in).

Using an example bot name of ``@machine-access-control``, the supported commands are:

* ``@machine-access-control status`` - List all machines and their current status. This command is the only one that is usable from channels other than the control channel.
* ``@machine-access-control oops <machine-name>`` - Set Oops'ed status on the machine with name ``machine-name``. This takes effect immediately, even if the machine is currently in use. You can use either the machine name or its alias (if configured).
* ``@machine-access-control lock <machine-name>`` - Set maintenance lock-out status on the machine with name ``machine-name``. This takes effect immediately, even if the machine is currently in use. You can use either the machine name or its alias (if configured).
* ``@machine-access-control clear <machine-name>`` - Clear all Oops and/or maintenance lock-out states on the machine with name ``machine-name``. You can use either the machine name or its alias (if configured).

**Note:** If a machine has an ``alias`` configured in ``machines.json``, the bot's responses will use the alias instead of the machine name for better readability.

**Note:** Machine names and aliases are matched case-insensitively, for both the at-mention commands above and the ``/oops-clear`` slash command below.

Clearing a Machine with ``/oops-clear``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

As a convenience for clearing Oops and maintenance lock-out states, MAC also provides a ``/oops-clear`` slash command. Like the control commands above, it can only be used from the ``SLACK_CONTROL_CHANNEL_ID`` channel; using it elsewhere returns a private message telling you so.

* ``/oops-clear <machine name>`` - Clear all Oops and/or maintenance lock-out states on the named machine (by name or alias). This is equivalent to the ``clear`` at-mention command.
* ``/oops-clear`` (with no machine name) - Open a modal with a single dropdown listing all machines that are currently Oopsed or locked-out. Select a machine and click ``Clear`` to clear it. If no machines are currently Oopsed or locked-out, you'll get a private message saying so instead.

In addition, changes to all machines' Oops and maintenance lock-out states will be posted as messages in the ``SLACK_OOPS_CHANNEL_ID`` channel.

.. _slack.override_logins:

Override Login Notifications
----------------------------

When a user with ``oops_override`` authorization performs an override login on an oopsed or locked-out machine, a notification is posted **only** to the ``SLACK_CONTROL_CHANNEL_ID`` channel with the format:

    ``Override login on <machine name> by <user name>.``

No notification is posted to the ``SLACK_OOPS_CHANNEL_ID`` channel for override events. This prevents confusing "un-oops" or "unlock" messages from appearing in the public channel when repair members are testing machines. When the override user removes their card, a logout message is posted to the control channel with an ``(override session)`` suffix.

.. _slack.reboot:

Control Unit Reboot Notifications
---------------------------------

When the server detects that a machine's control unit (MCU) has rebooted, a notification is posted to the ``SLACK_CONTROL_CHANNEL_ID`` channel with the reset reason reported by the unit:

    ``Machine <machine name> has rebooted (reset reason: <reason>).``

The reason is free text from the unit's firmware, e.g. ``Reset due to power-on event``, ``Reset due to task watchdog``, ``Brownout reset (software or hardware)`` or ``Software reset via esp_restart``. It is ``unknown`` for units running firmware that does not report it.

A unit can also send its first update after booting before it has determined its reset reason. The reboot is then reported with ``reset reason: unknown`` and one follow-up message is posted when the reason arrives:

    ``Machine <machine name> reset reason for last reboot: <reason>.``

See :ref:`http-api.reset-reason` for the corresponding log lines.

.. _slack.second_relay:

Second Relay Messaging
----------------------

For machines configured with a :ref:`second relay <configuration.machines-json.second_relay>`, Slack admin-channel messages include additional context about the accessory:

* RFID login by an operator authorized for both relays:

  .. code-block:: text

      RFID login on <machine> by authorized user <user>; <accessory> authorized

* RFID login by a primary-only operator (second relay denied):

  .. code-block:: text

      RFID login on <machine> by authorized user <user>; <accessory> NOT authorized — relay off

* RFID login when ``unauthorized_warn_only`` is set on the second relay:

  .. code-block:: text

      RFID login on <machine> by authorized user <user>; <accessory> WARN-ONLY override — relay on

* RFID login when ``always_enabled`` is set on the second relay:

  .. code-block:: text

      RFID login on <machine> by authorized user <user>; <accessory> always-enabled — relay on

The token ``<accessory>`` resolves to ``second_relay.alias`` if set, otherwise the literal ``second relay``. For second-relay-equipped machines, RFID logout messages append the text ``; both relays off`` to the admin-channel message. Control-channel lock, unlock, oops, and unoops messages include ``(both relays)`` in the message text; the public oops-channel messages are unchanged.

Single-relay machine messages are unchanged.
