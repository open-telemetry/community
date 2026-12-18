# OpenTelemetry managed assets

This file is intended to list all the assets controlled by OpenTelemetry.

Requests to create, update, or access these assets can be submitted as an
[OpenTelemetry community issue](https://github.com/open-telemetry/community/issues/new/choose).

## GitHub organization

Link: https://github.com/open-telemetry

- Admins: [@open-telemetry/admins](https://github.com/orgs/open-telemetry/teams/admins)

## Credential Storage

- [1Password Teams](https://1password.com/)
  - Team account: https://opentelemetry.1password.com/
  - https://github.com/1Password/for-open-source
  - PR: https://github.com/1Password/1password-teams-open-source/pull/364
  - Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)

## Community Resource Accounts

### AWS account

Link: http://cncf-aws-opentelemetry.signin.aws.amazon.com/

- Community account to published Lambda layers
- Admin: Tyler Benson [@tylerbenson](https://github.com/tylerbenson), Serkan Özal [@serkan-ozal](https://github.com/serkan-ozal), Warre Pessers [@wpessers](https://github.com/wpessers)

### Cloudflare account

Link: https://dash.cloudflare.com/

- Used for the OpenTelemetry Collector infrastructure for https://opentelemetry.io
- Admin: CNCF (via [CNCF Service Desk ticket](https://cncfservicedesk.atlassian.net/servicedesk/customer/portals)).

### FOSSA

We have an OpenTelemetry team under the CNCF's enterprise account.

Link: https://app.fossa.com/

- Admin: CNCF (via [CNCF Service Desk ticket](https://cncfservicedesk.atlassian.net/servicedesk/customer/portals)).
- Before submitting a FOSSA support request, contact Robert Kielty via
  [GitHub](https://github.com/RobertKielty) or
  [CNCF Slack](https://cloud-native.slack.com/archives/D0749BJ8JR2).
- Team admins: [@austinlparker](https://github.com/austinlparker), [@reyang](https://github.com/reyang), [@trask](https://github.com/trask)

### Special GitHub Action runners

#### CNCF-hosted Linux runners

CNCF provides the following [Linux runners](https://github.com/cncf/automation/blob/main/ci/README.md#custom-runners)
which are available to all repositories. Sizes range from the standard
2 CPU / 8 GB (comparable to GitHub's `ubuntu-latest` and `ubuntu-24.04-arm`)
up to 32 CPU / 128 GB:

x86/amd64 based:

- `cncf-ubuntu-2-8-x86`
- `cncf-ubuntu-4-16-x86`
- `cncf-ubuntu-8-32-x86`
- `cncf-ubuntu-16-64-x86`
- `cncf-ubuntu-24-96-x86`
- `cncf-ubuntu-32-128-x86`

ARM based:

- `cncf-ubuntu-2-8-arm`
- `cncf-ubuntu-4-16-arm`
- `cncf-ubuntu-8-32-arm`
- `cncf-ubuntu-16-64-arm`
- `cncf-ubuntu-24-96-arm`
- `cncf-ubuntu-32-128-arm`

CNCF and GitHub expect fair use of these provided resources.
Please ensure your workloads are optimized to avoid unnecessary usage.

Admins: CNCF (via [CNCF Service Desk ticket](https://cncfservicedesk.atlassian.net/servicedesk/customer/portals)).

#### Large Windows runners

Access to large Windows runners is available to repositories on request
(open a community issue), which will give access to the following GitHub-hosted runner:

- `otel-windows-latest-8-cores`

Note: these runners are pay-as-you-go.
CNCF and GitHub expect fair use of these provided resources.
Please ensure your workloads are optimized to avoid unnecessary usage.

Admins: [@open-telemetry/admins](https://github.com/orgs/open-telemetry/teams/admins)

#### Bare metal runners

Bare metal runners are available for benchmarking workloads.
See [How to use an Oracle bare metal runner](docs/how-to-use-bare-metal-runner.md)
for how to request access and use the runner.

##### `oracle-bare-metal-64cpu-1024gb-x86-64-ubuntu-24`

Hardware specification ([BM.Standard3.64](https://docs.oracle.com/en-us/iaas/Content/Compute/References/computeshapes.htm#bm-standard)):

| Component | Specification |
| --- | --- |
| Processor | 2-socket Intel Xeon Platinum 8358 (2.6 GHz base, 3.4 GHz max turbo) |
| OCPUs | 64 (128 vCPUs), 32 per socket |
| Memory | 1024 GB (2 NUMA nodes, 512 GB per node) |

Note: there is only one bare metal runner at this time, so
please ensure your workloads are optimized to avoid unnecessary usage.

Admins: [@open-telemetry/admins](https://github.com/orgs/open-telemetry/teams/admins)

SSH private keys are available in the SIG GitHub Admins 1Password vault.

[How to provision an Oracle bare metal runner](docs/how-to-provision-bare-metal-runner.md)

#### Linux/s390x runners

IBM provides linux/s390x runners for build and test automation on this platform. Access to these runners is available to repositories on request; please open a community issue to request access. The following runners are currently available:

- `ubuntu-24.04-s390x`
- `ubuntu-22.04-s390x`

Note: In response to your request, IBM may ask for additional information such as primary use cases for the runner or the link to the current existing actions workflow file(s). At this stage, the action runners are sized to fulfill common build and unit test tasks.

Admin: [@rrschulze](https://github.com/rrschulze)

### Google Cloud account

Link: https://cloud.google.com

- Community account to host https://go.opentelemetry.io
- Admin: [@austinlparker](https://github.com/austinlparker)
  (password is the same as admin@opentelemetry.io "Google Workspace account", available in the OpenTelemetry Governance 1Password)

### Google Cloud project for GKE Autopilot

Used for testing and managing [GKE Autopilot partner workload allowlists](https://cloud.google.com/kubernetes-engine/docs/how-to/autopilot-partner-workload-allowlist#create-allowlist)
(blessed to allow applying `WorkloadAllowlist` resources directly into clusters in this project without using an `AllowlistSynchronizer`).

- Project: `gke-autopilot-allowlist` (ID: `gke-autopilot-allowlist-485818`)
- Editors: [@dashpole](https://github.com/dashpole), [@svrnm](https://github.com/svrnm)
- Allowlist repository: https://gke-ap-allowlist.googlesource.com/OpenTelemetry (Gerrit review UI: https://gke-ap-allowlist-review.googlesource.com)
- Access groups (grant access to the allowlist repository and partner documentation):
  - `obi-maintainers@opentelemetry.io`
  - `ebpf-profiler-maintainers@opentelemetry.io`

### Grafana organization for SIG Security

Link: https://grafana.com/orgs/otelsigsecurity

- Used to provide an overview of open security incidents in the org and
  historical data on how quickly we respond to incidents
- Users: SIG-Security Maintainers, Technical and Governance Committees
- Admins: Juraci Paixão Kröhling @jpkrohling & Armin Ruech @arminru

The GitHub organization `open-telemetry-private` also exists for this purpose.

### Kapa.ai

Link: https://app.kapa.ai

- Provides the "Ask AI" assistant on https://opentelemetry.io and the hosted
  MCP server at https://opentelemetry.mcp.kapa.ai
- Provided at no cost through the
  [Kapa open source program](https://docs.kapa.ai/kapa-for-open-source)
- Owner account: admin@opentelemetry.io
- Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)

### Netlify

Link: https://app.netlify.com/login

- Used to manage domain names under opentelemetry.io
- Used to publish https://opentelemetry.io
- Admins: [@austinlparker](https://github.com/austinlparker), [@svrnm](https://github.com/svrnm), [@chalin](https://github.com/chalin), [@trask](https://github.com/trask)

### Oracle Cloud account

Link: https://www.oracle.com/cloud/sign-in.html

- Admin: [@austinlparker](https://github.com/austinlparker)
  (password is available in the OpenTelemetry Governance 1Password)

### Develocity

We have a [Develocity](https://gradle.com/develocity/) instance
available to Java projects using Gradle build system.

Link: https://develocity.opentelemetry.io

- GitHub organization secret: `DEVELOCITY_ACCESS_KEY`
- Secret stored in the OpenTelemetry Java 1Password vault
- Admin: [@trask](https://github.com/trask)


### Google Play SDK Console

We have a [Google Play SDK Console](https://play.google.com/sdk-console/about/) for the Android SDK to get
insights about the SDK.

Link: <https://accounts.google.com/ServiceLogin?service=androiddeveloper&passive=true&continue=https%3A%2F%2Fplay.google.com%2Fsdk-console%2F>

- SDK is verified via admin@opentelemetry.io
- Point of contact email is android-maintainers@opentelemetry.io
- Admin: [@open-telemetry/android-maintainers](https://github.com/orgs/open-telemetry/teams/android-maintainers)

### Fedora COPR

We have a [Fedora COPR](https://copr.fedorainfracloud.org/coprs/) account to build and publish RPM packages.

Link: https://copr.fedorainfracloud.org/coprs/opentelemetry/

- Point of contact email is packaging-maintainers@opentelemetry.io
- Admin: [@open-telemetry/packaging-maintainers](https://github.com/orgs/open-telemetry/teams/packaging-maintainers)

### openSUSE Build Service

We have a [OBS](https://build.opensuse.org/) account to build and publish Deb and RPM packages.

Link: https://build.opensuse.org/users/opentelemetry

- Point of contact email is packaging-maintainers@opentelemetry.io
- Admin: [@open-telemetry/packaging-maintainers](https://github.com/orgs/open-telemetry/teams/packaging-maintainers)

## Artifact repositories

### NuGet OpenTelemetry organization

Link: https://www.nuget.org/organization/OpenTelemetry

- All .NET SIG maintainers are administrators of this organization.
- Organization e-mail (cncf-opentelemetry-net-maintainers@lists.cncf.io) is owned by CNCF.

### MyGet OpenTelemetryCNCF account

Link: https://www.myget.org/feed/Packages/opentelemetry

- registered under the service account (cncf-opentelemetry-net-maintainers@lists.cncf.io).
- Individual accounts of .NET SIG maintainers are administrators of the OpenTelemetry feed.
- Admin: [manage members](https://www.myget.org/feed/Security/opentelemetry).

### NPM OpenTelemetry Organization

Link: https://www.npmjs.com/settings/opentelemetry/packages

- Ask any of the following people if you need access
- Owner: OpenTelemetry account `npmjs-account` (GC/TC have access to it)
- Member: Daniel Dyla @dyladan
- Member: Marc Pichler @pichlermarc
- Member: Trent Mick @trentm

### Crates

Link: https://crates.io/teams/github:open-telemetry:rust-publishers

Owners: [@open-telemetry/rust-publishers](https://github.com/orgs/open-telemetry/teams/rust-publishers)

### Maven

Link: https://repo1.maven.org/maven2/io/opentelemetry/

Maven doesn't have the concept of an "organization account",
but these individual OpenTelemetry members have been given rights to publish under `io.opentelemetry`:
* [@bogdandrutu](https://github.com/bogdandrutu)
* [@carlosalberto](https://github.com/carlosalberto)
* [@jack-berg](https://github.com/jack-berg)
* [@trask](https://github.com/trask)

### PyPI

Link: https://pypi.org/user/opentelemetry/

- Account email: python-maintainers@opentelemetry.io ([google group](https://groups.google.com/u/1/a/opentelemetry.io/g/python-maintainers))
- Password: Available in the OpenTelemetry Python 1Password vault

### PHP Extras

SIG Extra Repositories: https://github.com/opentelemetry-php

Owners:

- [@bobstrecansky](https://github.com/bobstrecansky)
- [@brettmc](https://github.com/brettmc)

Packagist: https://packagist.org/?query=open-telemetry

Owners:

- [@bobstrecansky](https://github.com/bobstrecansky)
- [@brettmc](https://github.com/brettmc)

## Communication channels

### CNCF Community Group

Used by the End-User SIG to organize events (e.g. OTel Q&A, OTel in Practice, feedback sessions, etc.).

CNCF are the owners of the group, so certain requests (e.g. adding/removing organizers) need to be requested via on of these:

* CNCF Service Desk
* https://github.com/cncf/communitygroups/issues

Link: https://ocgroups.dev/cncf/group/opentelemetry-live

- Owners: CNCF
- Lead Organizers (i.e. admins):
  - [@open-telemetry/sig-end-user-approvers](https://github.com/orgs/open-telemetry/teams/sig-end-user-approvers): listed on group page, registered using their personal CNCF Community accounts.
  - [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee) who can request changes via CNCF Service Desk tickets.


### opentelemetry-calendar-contributors Google Group

Used to provide write access to public OpenTelemetry calendar. See [docs/how-to-handle-public-calendar.md](docs/how-to-handle-public-calendar.md).

Link: https://groups.google.com/g/opentelemetry-calendar-contributors

- Owners: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
- Members: SIG maintainers and individuals appointed by maintainers

### OpenTelemetry Calendar Invites Google Group

Used to automatically invite members to all OpenTelemetry calendar events, so that time is blocked on their calendars.

Link: https://groups.google.com/g/opentelemetry-calendar

- Owners: @mtwo

### Mailing list cncf-opentelemetry-net-maintainers@lists.cncf.io

- Used to register service accounts and as a NuGet OpenTelemetry organization e-mail. All .NET SIG maintainers are part of this list. Owned by CNCF.
- Admin: [add member](https://lists.cncf.io/g/cncf-opentelemetry-net-maintainers/).

### Mailing list cncf-opentelemetry-ruby@lists.cncf.io

- Used as a service account e-mail for Ruby SIG. All Ruby SIG maintainers [@open-telemetry/ruby-maintainers](https://github.com/orgs/open-telemetry/teams/ruby-maintainers) are moderators of this list. Owned by CNCF.
- Moderators: [add member](https://lists.cncf.io/g/cncf-opentelemetry-ruby/members).

### Mailing list cncf-opentelemetry-governance@lists.cncf.io

- Private mailing list for OpenTelemetry Governance Committee.
- All GC members AND CNCF reps (Amye Scavarda Perrin, Chris Aniszczyk, Taylor Waggoner) are on the list and are list moderators.
- Admin: CNCF (via [CNCF Service Desk ticket](https://cncfservicedesk.atlassian.net/servicedesk/customer/portals)).

### (Deprecated) Zoom accounts

- Accounts
  - cncf-opentelemetry@cncf.io
  - cncf-opentelemetry-meeting-1@cncf.io
  - cncf-opentelemetry-meeting-2@cncf.io
  - cncf-opentelemetry-meeting-3@cncf.io
  - cncf-opentelemetry-meeting-4@cncf.io
- Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
- Note: while the account passwords are available in the Governance Committee 1Password, logging in from a new IP
  address will require being a member https://lists.cncf.io/g/cncf-otel-zoomadmins with role owner so you can see
  pending (unapproved) messages and retrieve the One-Time Password that is sent when you log in.
  To join https://lists.cncf.io/g/cncf-otel-zoomadmins, go to that URL and click "Apply For Membership In This Group".
  Then ask in the [#opentelemetry-gc](https://cloud-native.slack.com/archives/C01S673T1NE) for someone to approve your
  membership and then to give you owner rights.
  Messages take ~7 minutes to show on the [Pending folder](https://lists.cncf.io/g/cncf-otel-zoomadmins/pending).

### Zapier account

Link: https://zapier.com

- Used to automatically add links to Zoom meeting recordings to the
  [deprecated Google spreadsheet](https://docs.google.com/spreadsheets/d/1SYKfjYhZdm2Wh2Cl6KVQalKg_m4NhTPZqq-8SzEVO6s)
- Used to automatically add repo maintainers to new security incidents
- Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
  (GitHub password is available in the OpenTelemetry Governance 1Password)

### Google Workspace accounts

- Accounts
  - admin@opentelemetry.io
- Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
- Used to manage the OpenTelemetry community calendar
- Used to manage the [Google Custom Search](https://programmablesearchengine.google.com/) for [opentelemetry.io/search](https://opentelemetry.io/search/)

### Google account for cncf-opentelemetry-governance@lists.cncf.io

- Admins: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
- Used for community Google Docs
- Used to manage Zoom

## Social media channels

### BlueSky

Link: https://bsky.app/profile/opentelemetry.io

### Buffer

Used to publish to the different social media channels.

Link: https://publish.buffer.com/

### LinkedIn

Link: https://www.linkedin.com/company/opentelemetry

### Mastodon

Link: https://fosstodon.org/@opentelemetry

### YouTube

Link: https://www.youtube.com/channel/UCHZDBZTIfdy94xMjMKz-_MA/videos

- Ask any of the following people if you need to manage the feed:
  - Owners: Amye Scavarda Perrin (CNCF rep), Sergey Kanzhelev
  - Managers: Alolita Sharma, Alan West, Austin Parker, Ben Sigelman, Eddy Nakamura

## Bot accounts

Related: [Guidelines for adding new GitHub extensions](./docs/using-github-extensions.md).

### Easy CLA

This is not really an OpenTelemetry asset as we do not have any credentials or admin access for it.

For support:
* Check the [EasyCLA status page](https://status.linuxfoundation.org/)
* Open an [OpenTelemetry community issue](https://github.com/open-telemetry/community/issues/new/choose)
* Ask in the [`#easycla`](https://cloud-native.slack.com/archives/CK8QVEXQB) Slack channel
* Open an [EasyCLA Jira ticket](https://jira.linuxfoundation.org/plugins/servlet/desk/portal/4/create/143)

### Docker Hub

https://hub.docker.com/u/otel is a Docker-Sponsored Open Source organization.

Minimum-scoped Docker Hub organization access tokens should be used to push images.

- Admins
  - [@austinlparker](https://github.com/austinlparker)
  - [@jsuereth](https://github.com/jsuereth)
  - [@tigrannajaryan](https://github.com/tigrannajaryan)
  - [@trask](https://github.com/trask)

### `otelbot`

This is a [GitHub App] owned by [@open-telemetry](https://github.com/open-telemetry) that you can use when
automating common GitHub tasks in OpenTelemetry repos such as release automation tasks.

This GitHub App has the following permissions:

- Read access to metadata
- Read and write access to pull requests
- Read access to org members and teams

Admins
- [@open-telemetry/admins](https://github.com/orgs/open-telemetry/teams/admins)

This GitHub App addresses two common issues:

1. Since you can't push directly to `main` from workflows (due to branch protections), the next best thing is to
   generate a pull request from the automation and use an account which has signed the CLA as the commit author.

   The `otelbot` GitHub App is on the EasyCLA allowlist, and you can assign it as the commit author in your automation:

   ```
   git config user.name otelbot[bot]
   git config user.email 197425009+otelbot[bot]@users.noreply.github.com
   ```

   It is recommended to push to branch names that start with `otelbot/`, and to add a branch protection
   rule for `otelbot/**/*` with the same setup as documented for
   [`dependabot/**/*`](docs/how-to-configure-new-repository.md#branch-protection-rule-dependabot).

   > [!WARNING]
   > Branch protection rule **ordering** matters, so you will need to delete the `**/**` branch protection rule temporarily, then add the `otelbot/**/*` branch protection rule, then add back the `**/**` branch protection rule.

2. When you use the built-in `secrets.GITHUB_TOKEN` to generate a pull request from inside a [GitHub Action], workflows on that pull request
   require approval from a user with write access to the repository before they can run.

   The OpenTelemetry GitHub organization has a GitHub Action secret (`OTELBOT_PRIVATE_KEY`)
   and a GitHub Action variable `OTELBOT_APP_ID` that can be used to create a GitHub App token
   which will bypass this manual approval step, e.g.

   ```
   - uses: actions/create-github-app-token@v1
     id: app-token
     with:
       app-id: ${{ vars.OTELBOT_APP_ID }}
       private-key: ${{ secrets.OTELBOT_PRIVATE_KEY }}

   - name: Create pull request
     env:
       # using a GitHub App token so workflows run automatically without requiring manual approval
       GH_TOKEN: ${{ steps.app-token.outputs.token }}
     run: ...
   ```

> [!WARNING]
> The `otelbot` is and needs to remain a **_public_ GitHub App** in order for EasyCLA to be able to verify its CLA status.

[GitHub Action]: https://docs.github.com/en/actions
[GitHub App]: https://docs.github.com/en/apps

### `otelbot` (SIG-specific)

SIG-specific `otelbot` GitHub apps are for repositories that need to run automations
with permissions beyond the main `otelbot`.
Each of these apps is scoped to a single repository with dedicated credentials.

SIG-specific `otelbot` apps are on the EasyCLA allowlist.

**Usage in GitHub Actions**:

(replacing `_JAVA_CONTRIB_` with the SIG-specific name)

```yaml
# Pattern follows the official actions/create-github-app-token example:
# https://github.com/actions/create-github-app-token#configure-git-cli-for-an-apps-bot-user
- uses: actions/create-github-app-token@v3
  id: app-token
  with:
    client-id: ${{ vars.OTELBOT_JAVA_CONTRIB_CLIENT_ID }}
    private-key: ${{ secrets.OTELBOT_JAVA_CONTRIB_PRIVATE_KEY }}

- name: Get GitHub App User ID
  id: get-user-id
  env:
    GH_TOKEN: ${{ steps.app-token.outputs.token }}
  run: echo "user-id=$(gh api "/users/${{ steps.app-token.outputs.app-slug }}[bot]" --jq .id)" >> "$GITHUB_OUTPUT"

- name: Automated task
  env:
    GH_TOKEN: ${{ steps.app-token.outputs.token }}
  run: |
    # SIG-specific otelbot apps are on the EasyCLA allowlist
    git config user.name  '${{ steps.app-token.outputs.app-slug }}[bot]'
    git config user.email '${{ steps.get-user-id.outputs.user-id }}+${{ steps.app-token.outputs.app-slug }}[bot]@users.noreply.github.com'
    # Your automation commands here
```

- Admins: [@open-telemetry/admins](https://github.com/orgs/open-telemetry/teams/admins)

Use the [`create_otelbot_app.py`](https://github.com/open-telemetry/admin/blob/main/scripts/create_otelbot_app.py) script to create a new SIG-specific otelbot.
Note: `open-telemetry/admin` is a private repository, accessible only for OpenTelemetry maintainers.

### `@opentelemetrybot` GitHub user

[@opentelemetrybot](https://github.com/opentelemetrybot) is a GitHub user
that can be used for automation that requires a real GitHub user rather than a GitHub App.

For example, the [open-telemetry/opentelemetry-operator](https://github.com/open-telemetry/opentelemetry-operator)
repository has an automation that sends PRs to external GitHub organizations, and so a real GitHub user
is required (at least without asking the external GitHub organization to install a GitHub App).

### Slack

The slack user [`OpenTelemetry Admin`](https://cloud-native.slack.com/archives/D07EGBA9V6E) is community owned and can be
used for self-servicing slack (e.g. as Channel Manager to rename spaces).

- Owners: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
  (To login, go to <https://cloud-native.slack.com/>, click Sign In With Google and login as <admin@opentelemetry.io>.
  Click `Cancel` when you are asked to open slack in the app, and wait for the link `use Slack in your browser` to be
  available and use that.)

#### Slack app

Link: https://cloud-native.slack.com/marketplace/A0B37EY9PD2-opentelemetry-notifications

- Slack capability: incoming webhook.
- Owners: [@open-telemetry/governance-committee](https://github.com/orgs/open-telemetry/teams/governance-committee)
- App management link: https://api.slack.com/apps/A0B37EY9PD2

## Security

The SIG Security has access to the following tools, with GC and TC members welcome to request access to them as well.
Find more details under [`tools`](https://github.com/open-telemetry/sig-security/tree/main/tools/) on the [SIG Security
GitHub repository](https://github.com/open-telemetry/sig-security).

* Advisories Dashboard
* Snyk

## GitHub Action Observability Infrastructure

All GitHub actions emit webhook events through a GitHub application to an
OpenTelemetry collector hosted in a Kubernetes cluster within Oracle Cloud. The
events are converted to traces and sent to a Honeycomb Open Source account.

- The infrastructure as code exists in the
  [adrielp/otel-o11y-infra](https://github.com/adrielp/otel-o11y-infra) private
  repository.
- The GitHub app exists within the OpenTelemetry GitHub account. It is managed
  by OpenTelemetry organization admins and [Adriel
  Perkins](https://github.com/adrielp)
- The webhook endpoint goes through a CloudFlare Zero Trust account owned by
  Adriel Perkins.
- The Kubernetes cluster is currently hosted in OpenTelemetry's Oracle Cloud
  Account on a dedicated Virtual Machine.

