# The steps of a migration of the prover side

This file holds the steps 3 to 8 of a migration, and a run opens it where the steps 1 and 2 find something to move.

<!-- markdownlint-disable MD029 -->

3. Move the pins, with the proposal's commands in their order.
   Where the proposal ends with "restart the session, then read the pins again", a command before it having moved a plugin or the marketplace, the session stops there: it names the files the step edited, tells the person to restart the session and to call `/formal:migrate` again, and takes no further step, so that the rest is done by the new release's text and scripts.
   Where it ends with "read the pins again", run the probe again and go on.
4. Take what the **Upgrading** paragraphs of step 2 ask.
   Decide from the project's tree which of their steps concern `formal.toml`, the workspace, the prover's instructions or the hooks; each is taken on the person's word.
5. Replace a stale generator.
   Where the probe reports the workspace's generator stale, replace it with the `land` skill's copy on the person's word, as the proposal `generator of DIR` shows, and regenerate each manifest with the project's `[manifest] generate` commands, run in the workspace after a build: a manifest written by the older generator lacks what the new one writes.
   A difference that is the project's own edit, kept on purpose, is left in place when the person says so.
6. Verify and report.
   `formal check`, and `flow check` where the research plugin is set up; then what was moved, replaced, regenerated and declined, each declined step with its command.
   Where the probe still proposes something, or the paragraphs changed what the setup writes, the report names `/formal:init` as the next step, which re-checks `formal.toml`, the instructions file and the hooks.
7. Propose one commit.
   Name the files this migration wrote or changed, by path, the pin files a step edited before a restart among them, and ask the person once, through the agent's question tool where it has one, whether to commit them, with the message `research-kit vB on the prover side`, B the release the probe names for this plugin; on a yes, stage those files alone and commit.
   Where the folder is no repository, say so in the report and leave the commit.
8. Tell the person to start a new session, and why: a session loads the instructions file and the plugin's skills, agents and hooks once, at its start, so this one does not hold what the migration wrote.
