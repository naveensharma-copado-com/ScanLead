# My LLM for Salesforce

Adds a **My LLM Chat** component to any Salesforce org, plus a **Generate with My LLM**
action for Flow and Agentforce. Every org that installs it talks to the same hosted model,
each with its own API key.

What's inside (`force-app/main/default`):

| Piece | What it does |
|---|---|
| `externalCredentials/MyLLM` + `namedCredentials/MyLLM` | Model URL, and adds `Authorization: Bearer <API key>` to every call |
| `classes/MyLLMController` | Apex that calls `POST /v1/generate` |
| `classes/MyLLMAction` | Invocable action for Flow and Agentforce |
| `lwc/myLlmChat` | The chat box (App, Home, Record pages, Utility Bar, Tab) |
| `flexipages/My_LLM` + `tabs/My_LLM` | A ready-made **My LLM** tab with the chat on it |
| `permissionsets/My_LLM_User` | Gives users access to the Apex and the API key |

## Step 1. Host the model (once, by the model owner)

1. Sign in at [render.com](https://render.com) with GitHub.
2. **New > Blueprint**, pick this repo and the branch with `render.yaml`. Render builds the Dockerfile.
3. When it's live, note the URL (for example `https://your-model-host.example.com`) and, under
   **Environment**, the generated `MYLLM_API_KEY`.
4. Check it: `curl https://your-model-host.example.com/health`

Free Render instances sleep after 15 minutes idle, so the first prompt after a break can take about a minute.

**Giving other orgs access.** Add one key per org to `MYLLM_API_KEYS` (comma-separated) on Render.
Remove a key to cut that org off.

## Step 2. Put it in a Salesforce org

### Option A: deploy the source (your own org)

```bash
npm install -g @salesforce/cli
cd salesforce
# Put your model URL in namedCredentials/MyLLM first (or set it in Setup after deploying).
sf org login web --alias myorg
sf project deploy start --target-org myorg --test-level RunSpecifiedTests --tests MyLLMControllerTest
sf org assign permset --name My_LLM_User --target-org myorg
```

### Option B: install the package (anyone's org)

Build an unlocked package once (needs a Dev Hub org: Setup > Dev Hub > Enable):

```bash
cd salesforce
sf org login web --set-default-dev-hub --alias devhub
sf package create --name "My LLM" --package-type Unlocked --path force-app --no-namespace
sf package version create --package "My LLM" --installation-key-bypass --code-coverage --wait 30
sf package version promote --package "My LLM@1.0.0-1"
```

The last command prints an install link like
`https://login.salesforce.com/packaging/installPackage.apexp?p0=04t...`. Share it: any admin opens it
in their org and clicks **Install**.

## Step 3. Set the API key in the org (every org, once)

The key is a secret, so it's never in the code or the package.

1. Setup > **Named Credentials** > **External Credentials** tab > **My LLM**.
2. Under **Principals**, edit **MyLLMPrincipal** > **Add** an authentication parameter:
   name `ApiKey`, value = the org's API key. Save.
3. Set the model URL: Named Credentials tab > **My LLM** > Edit > URL.
4. Setup > **Permission Sets** > **My LLM User** > Manage Assignments > add the users.

## Step 4. Use it

- **My LLM tab:** open the App Launcher and search for **My LLM**. The chat is already on it.
- **Chat box:** open any Home, App or Record page > Edit Page > drag **My LLM Chat** onto it > Save and activate.
  Or add it to an app's Utility Bar (Setup > App Manager > Edit > Utility Items).
- **Flow:** add an Action element > category **My LLM** > **Generate with My LLM**.
- **Agentforce:** Setup > Agentforce Assets > Actions > New Agent Action > Reference Action Type **Apex**
  > **Generate with My LLM**, then add it to an agent topic.

## Troubleshooting

| Message in the chat | Fix |
|---|---|
| `My LLM rejected the API key` | The `ApiKey` in step 3 doesn't match a key on Render |
| `We couldn't access the credential(s)` | Assign the **My LLM User** permission set |
| `Could not reach My LLM: Read timed out` | The free host was asleep, or the reply was too long for a small server. Send again, or lower **Max new tokens** on the component (default 60) |
| `Unable to tunnel through proxy` / endpoint not found | Fix the URL on the **My LLM** Named Credential |
