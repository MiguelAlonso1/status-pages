# EWCR Developer Workbench

> Architecture, requirements, delivery plan, and Claude Code multi-agent implementation brief
> Version 1.1 | December 18, 2026 | Owner: Miguel Alonso
> Status: Proposed architecture; Phase 0 discovery largely done (section 3); security and hosting approvals pending

## 0. What changed in v1.1 (review of v1.0)

| # | Change | Why |
|---|---|---|
| 1 | **Section 3 rewritten with verified facts** (ACRS server/db/tables/joins/status values, ERNIE profile table columns, GitHub repo and team workflow, status-pages data format, network findings) | Discovery was run on 2026-12-18 with read-only queries; v1.0 listed these as unknown |
| 2 | **ERNIE database is `ERNIE_DevV4_2`** (the app's `AETH_Development2`), not `ERNIE_DevV4` | Verified: `tblUserNew` is read there |
| 3 | **Commit-first GitHub evidence.** The team commits straight to `master` (`EWCR 20500 - ...`); PRs exist only for peer-review branches | A PR-first design would report "no PR" for almost every EWCR. `NO_MATCHING_PR` is not a defect in this workflow |
| 4 | **Local git clone adapter added** (read-only `git` CLI on the developer's clone) as the primary commit/ancestry source; GitHub REST API secondary | No token, no rate limit, works over the existing SSH setup. Unauthenticated `api.github.com` calls already fail with 403 rate-limit from the corporate egress IP |
| 5 | **Hosting phased: local-first.** v1 runs the feature slices *inside* the Windows app as the signed-in user; the ASP.NET Core API becomes an optional later host of the *same* slices | A hosted API needs a server, a service identity, Kerberos/delegation decisions and IT approval - the longest pole. Local-first ships a usable `.exe` to the team sooner, with each developer's own SQL permissions (least privilege) and no double-hop problem |
| 6 | **"Blazor Interactive Server" answered with a dev/web host** (`Ewcr.DevHost`) that reuses the RCL - used by AI agents and Playwright for UI checks, optional browser use later | MAUI Hybrid cannot use Interactive Server circuits (v1.0 note kept). The web host gives the wish *and* an AI-testable UI |
| 7 | **Android deferred** to an optional later phase; v1 = Windows 11 desktop with responsive (mobile-friendly) layout | Android needs the hosted API + OIDC + VPN/MDM approvals; "mostly a Windows 11 desktop app" |
| 8 | **Packaging: unpackaged, self-contained Windows build** (folder with `Ewcr.Workbench.exe`, zipped) as the team "executable"; signed MSIX optional | MSIX needs a trusted signing certificate and IT distribution; the unpackaged build runs on any managed Windows 11 PC with WebView2 |
| 9 | **New section 7: AI-friendly architecture** (slice docs, fakes/fixtures, headless CLI, Playwright via DevHost and WebView2 CDP, AI-readable logs, architecture tests, slice template) | The main goal of the architecture is easy AI development and troubleshooting |
| 10 | **NuGet list with licence warnings** (MediatR, AutoMapper, FluentAssertions, ImageSharp are commercial/split-licensed now) | "Official, safe" packages only; avoid licence surprises |
| 11 | **Read-only enforcement made concrete** (SELECT-only guard + always-rollback transaction, `SaveChanges` disabled, no-tracking) - already proven in `acrs-query.ps1` | Conventions alone are not enforcement; DB-side `db_datareader` still requested |
| 12 | **Repository hygiene warning**: server names, schemas and real data must not go to a public/personal repo | The draft repo is planned on a personal GitHub account |
| 13 | Reconciliation example for EWCR 20500 replaced with the real observations of 2026-12-18 | Shows the rules against real data |
| 14 | Agent plan aligned with the existing Claude Code setup (Opus orchestrator, Sonnet sub-agents, daily cost cap, worktrees, verification gates) | Matches how this team already works |
| 16 | **Mock data package + test catalog + Playwright tests** (section 16.1-16.3): LocalDB copies of the ACRS/ERNIE tables with invented data, JSON fakes, golden results, git/GitHub fixtures, numbered test cases, browser tests in light/dark at 3 widths | So the coding agent can build and prove functional code (reports, grids, filters, export) without touching company databases |
| 15 | **New FR-11 Reports and data explorer**: ACRS-style reports (run the user's and team's saved ACRS report definitions, build new ones from the ACRS field catalog), MudDataGrids with filtering/grouping by developer etc., saved views, Excel export | Owner request 2026-12-18; ACRS keeps its report engine in `tblReportFields` (330 fields) + `tblReportDefs` (878 saved reports) - verified read-only |

## 1. Executive summary

Build a **read-only EWCR Developer Workbench** for Windows 11 that consolidates, per EWCR (for example `20500`):

- **ACRS** - the legacy change-request system (request, status, roles, dates, history, milestones, obstacles, deployments);
- **the developer's local work** - today recorded in `status-pages` ("Miguel's tracker": `data.json`) plus review evidence folders (reports, V4-vs-Web comparisons, hand checks, ticket comments);
- **Git/GitHub** - commits on `master` that reference the EWCR, branches, merge ancestry, and (when present) PRs, reviews and checks;
- **ERNIE developer profiles** - `tblUserNew` in the ERNIE DEV database.

The central experience is an **evidence-based reconciliation**: each source keeps its own facts; the app shows where they agree, where they disagree, and why - without ever writing to a source system.

**Recommended architecture:** a modular monolith with **Vertical Slice Architecture**, query-focused **CQRS**, feature folders, a thin **.NET MAUI Blazor Hybrid** Windows client, a shared **Razor Class Library (RCL)** with MudBlazor, and a **backend boundary** (`IWorkbenchBackend`) that in v1 runs the slices in-process and later can be served by an ASP.NET Core API without changing the slices. No microservices, no message bus.

**Hosting distinction (kept from v1.0):** MAUI Blazor Hybrid renders Razor components locally inside `BlazorWebView`; it does **not** use Interactive Server circuits. Interactive Server is used only by `Ewcr.DevHost` (and an optional future browser host), which reuses the same RCL.

## 2. Technology decisions

| Concern | Decision | Notes |
|---|---|---|
| Runtime and language | .NET 11, C# 15 | Pin the SDK in `global.json`; `Nullable` enabled; `TreatWarningsAsErrors` in CI |
| Desktop | .NET MAUI Blazor Hybrid, **Windows 11 (x64)** | WinUI 3 / Windows App SDK self-contained |
| Mobile | Responsive layout now; **Android later** (optional phase) | Needs hosted API + OIDC (section 12) |
| Dev/web host | ASP.NET Core Blazor Web App, **Interactive Server**, localhost | Same RCL; used by agents/Playwright; optional browser access later |
| UI | **MudBlazor 9.16.0** (verify on nuget.org before pinning) | MudThemeProvider (light/dark/system), MudDataGrid (server data), MudTabs, MudCard, MudAvatar, MudChip, MudDrawer, MudSkeleton |
| Backend boundary | `IWorkbenchBackend` with `InProcessBackend` (v1) and `HttpBackend` (later) | Same contracts; slices unaware of the host |
| Optional API | ASP.NET Core 11 minimal APIs (endpoint groups), Windows auth (Negotiate) | Phase 7; hosts the same slices |
| Relational access | EF Core 11 (SqlServer) for ERNIE profile + simple ACRS reads; **Microsoft.Data.SqlClient + explicit SQL** for wide/legacy ACRS reads | Separate read-only contexts; no migrations; no lazy loading |
| Git evidence | **Local clone via `git` CLI** (read-only commands) | Primary for commits, branches, ancestry |
| GitHub API | Typed `HttpClient` (or Octokit) with per-user token | PRs, reviews, checks; authenticated only |
| Caching | `HybridCache` (in-memory) with per-source TTLs | Stale data shown as stale |
| Resilience | `Microsoft.Extensions.Http.Resilience` | Timeouts, retries with jitter, circuit breaker per source |
| Diagnostics | OpenTelemetry (traces/metrics/logs) + local JSON log file | Correlation IDs; redaction |
| Windows distribution | **Unpackaged self-contained build** (zip of a folder with `Ewcr.Workbench.exe`); signed MSIX optional | WinUI 3 does not support single-file publish: the "executable" is a folder |
| Tests | xUnit v3, bUnit, Playwright, architecture tests | Section 16 |

## 3. Verified inputs (discovery 2026-12-18) and remaining gaps

All checks below were **read-only** (SELECT only, inside a rolled-back transaction, the developer's own Windows login).

### 3.1 ACRS (change-request system)

- **Client:** WinForms (.NET Framework 4.8, Infragistics) at `C:\Users\Public\ACRS\ACRS.exe`, installed from a network share. No API, no web service. Screens (from `ACRS screenshot.docx`): Main, Recently Viewed, My Current Work, My Obstacles, Work I'm Associated With, Reports; request detail with overview, impacts, development, deployments, testing, contributors, obstacles, release dates, attachments, notes/history. Built-in Excel exports exist (e.g. `ACRS_MCW_Export.xlsx`).
- **Database:** `Server=ACRSDevDb; Database=DACRST000; Integrated Security` (given by the owner; the developer's login `AETH\N687914` can read it). **Open:** the name says "Dev" - confirm whether it is the system of record or a refreshed copy (data looked current: EWCR 20542, assigned 2026-12-16, was present).
- **Schema guide:** `C:\Users\N687914\Documents\peer-reviews\acrs\ACRS-SCHEMA.md` (+ `acrs-schema.csv`): 4 tables, 345 columns, types/sizes/nullability; columns used by the current query are marked.
- **Key tables** (join key `intSysId`):
  - `tblRequests` - one row per request: `system` nvarchar(25) (e.g. `ERNIE Web`), `reqId` int (the EWCR number), `status` nvarchar(50), `environment` nvarchar(15), `reqState` nvarchar(25), `targetDate` datetime2(0), `simpleDesc` nvarchar(175), `assignedTo` nvarchar(150), `programmer`/`pgmrPeerReviewer`/`lead` nvarchar(50), `dateImplemented`, `lastUpdGMT`, plus many impact/test/deploy columns.
  - `tblRequestAssignments` - who holds which role: `usrName` nvarchar(50) (**display name**, e.g. "Miguel Alonso"), `role` nvarchar(50) (`Programmer`, `Programmer Peer Reviewer`, `Contributor - Programming Contributor`, ...), `dueDate`, `currentRole` bit.
  - `tblRequestDateTime` - planned/actual dates and hours per phase (`pgmrDueDate`, `pgmrCompleteDate`, `pgmrPeerReviewerDueDate`, ...).
  - `tblUsers` - `loginName` nvarchar(50) <-> `usrName` nvarchar(50). **Identity mapping:** Windows login -> `tblUsers.loginName` -> `usrName` -> assignments. Joining on a display name is fragile (renames, duplicates): treat as a documented risk.
  - Also present and relevant: `tblHistory` (notes per request: `noteType`, `dateEnteredGMT`, `enteredBy`, `role`, `note`), `tblRequestMilestones` (status/environment changes with date and user - the best source for a timeline), `tblObstacles`, `tblRequestDeployments`, `tblRequestAttachments`, `tblUserMRV` (Recently Viewed), `tblStatus` (status order per system).
- **Report engine (ACRS Reports window):**
  - `tblReportFields` (330 rows) = the field catalog: `fldName` nvarchar(50), `fldType` (S string, D date, I int, R real, B bit, T text), `displayFldName` nvarchar(50), `sqlFldName` nvarchar(max) = the SQL expression (plain columns like `r.[status]`, `dt.[pgmrDueDate]`, and calculated ones with `ISNULL`, `IIF`, `GetDate()`), `default` bit, `memoFld` bit, `rptGrp` (B Contributors, C Calculated, D Development, H Overview, I Impacts, O Other/Accounts, P Deploy, R Release/due dates, S Stage, T Testing, U UAT, W Workaround), `fldChk`. Table aliases used: `r` = tblRequests, `dt` = tblRequestDateTime, `rl` = release table, `lkTd` = training docs.
  - `tblReportDefs` (878 rows) = saved reports: `rptId`, `rptType` (`M` = a user's layout of My Current Work, `A` = a user's layout of All Work I'm Associated With, `U` = user-built report, `O` = team/org report, e.g. "MMACT Team", "LJ Reports", "UPT Team"), `usrId`, `org`, `rptDesc`, `lastRunGMT`, `views`, and `rptDef` nvarchar(max) in a pipe format, segments separated by `:` -
    `RC|<FIELD>|<value>|<n>` = criterion (e.g. `RC|SYSTEM|ERNIE Web|0`, `RC|REQSTATE|Open|0`, `RC|TGTDATESTART|12/08/2026|0`),
    `FS|<FIELD>|<position>|<width px>` = selected column,
    `OB|<FIELD>|Ascending/Descending|<n>` = sort.
    Example (rptId 839 "ERNIE Web Target Date"): criteria system = ERNIE Web, state = Open, target date from 12/08/2026; 20 columns; sort by programmer.
- **Status values seen:** `Pending Programming`, `Programming In Progress`, `Pending Programming Peer Review`, `Programming Complete, Ready To Deploy`; environment `Programming`; reqState `Open`. Implementation is signalled by `dateImplemented`.
- **Working reference code:** `Documents\peer-reviews\scripts-local\acrs-query.ps1` (read-only guard) and `acrs\my-current-work.sql` (My Current Work query) - port both ideas.

### 3.2 ERNIE DEV database (developer profiles)

- `WVMTERNIEDb01.Aeth.aetna.com`, database **`ERNIE_DevV4_2`** (the web app's `AETH_Development2`).
- `tblUserNew` (30 columns): `ID` int, `UserName` varchar(25), `UserFirstName`/`UserLastName` varchar(30), `Email` varchar(100), `Phone` varchar(50), `AetnaID` varchar(20), `UserLocation` varchar(50), `UserType` varchar(50), rights bits (`AdministratorRights`, `DeveloperRights`, `ApplicationOwner`, `ProposalOwner`, `MarketingAdmin`, `TestUser`, `ReadOnlyUser`, ...), `Medical`/`Dental`/`Vision` bits, `LastLogin`/`LastLogout` datetime, `Notes` varchar(max).
- **Profile fields to show (proposal):** first/last name, user name, location, user type, LOB bits, role bits (as chips). **PII** (`Email`, `Phone`, `AetnaID`, `Notes`): show only to the user themselves, never log. **Open:** confirm `UserName` = Windows login (N-number) for the mapping.

### 3.3 Git and GitHub

- Repository: `github.com/cvs-legacy-source-code/LRBActuarial_Aetna.LRBActuarial.ERNIEWeb`, default branch **`master`**; submodules `Aetna.LRBActuarial.ERNIE_V4` (branch `ERNIE_V4_R202701`) and `Aetna.LRBActuarial.ERNIEProposal`.
- **Team workflow:** tickets are committed **straight to master**; commit subject carries the EWCR: `EWCR 20500 - Run Phase III review process prompt on ...`, `EWCR 20500: ...`, `EWCR 20529 : ...` (separator varies), followed by merge commits of `origin/master`. Feature branches `EWCR/<n>-<Form>-P3`; **PRs only for peer-review branches** `EWCR/<n>-<Form>-review*`. Approvals happen in **ACRS** (Programmer Peer Reviewer role), not as GitHub reviews.
- **Accounts:** enterprise-managed style (`Miguel-Alonso2_cvsh`); org policies may restrict PATs / require SSO authorization.
- **Network (measured):** git over **SSH** works (Windows OpenSSH key). Git over HTTPS was blocked by the corporate gateway since about Oct 26. `https://github.com` answers; `https://api.github.com` answers **403 rate limit exceeded** for unauthenticated calls (shared egress IP) - **every API call must be authenticated**.
- **Deployment evidence:** none in GitHub; deployment facts come from ACRS (`tblRequestDeployments`, `dateImplemented`, environment dates).

### 3.4 status-pages ("Miguel's tracker")

- Repo `MiguelAlonso1/status-pages`; local working copy `C:\Users\N687914\Documents\status-pages`. `python build.py` fills `templates/page.html` from `data.json` + `config.json` into a single `dist/index.html`.
- `data.json`: `{ "asOf": "YYYY-MM-DD", "items": [ ... ] }`; item fields `app`, `title`, `kind` (work type: Phase III, Peer review, Rework, ...), `status` (`blocked|waiting|next|in-progress|planned|done`), `waitingOn`, `due`, `ado`, `refs` (e.g. `"EWCR 20500"`), `lastUpdate`, `closed`, `done`, `next`, `notes`, and local extensions `links` [{label, href}], `acrs` {status, environment, role, current, assignedTo, targetDate, lastUpd, syncedAt}, `returnedBy`, `returnRound`.
- Synced from ACRS once a day by `Documents\peer-reviews\scripts-local\acrs-to-tracker.ps1` (read-only on ACRS).
- **Evidence folders** referenced by `links`: worktree `docs/review/<Form>/...` (grid-conversion.md, parity-scan.md, P3 chain yaml), `Documents\peer-reviews\<EWCR>\` (`visual-check\compare.html`, `HAND-CHECK.md`, robot/mock reports, `ticket-comment.txt`).

### 3.5 Still open (see section 19)

ACRS system-of-record question; `tblUsers.loginName` format; `tblUserNew.UserName` mapping; GitHub token type allowed by the org; whether teammates have ACRS DB read access with their own login; code-signing certificate; MudBlazor 9.16.0 availability and .NET 11 compatibility on the pinned SDK.

## 4. Product goals and scope

The app must answer:

1. What EWCRs am I assigned to, working on, waiting for, or overdue on? (ACRS My Current Work + tracker)
2. What does ACRS say about the request, its history and milestones?
3. What does my local tracker say I did, what remains next, and where is the evidence (reports, comparisons, hand checks, ticket comment)?
4. Which commits on `master` (and which branches/PRs) reference this EWCR?
5. Is the change on `master` (ancestry), and are submodule pointers consistent?
6. Is there deployment evidence (ACRS), or only repository evidence?
7. Where do sources disagree, and what evidence supports each conclusion?
8. Who owns the work (ACRS roles) and what profile information is available?

**Scope v1:** Windows 11 desktop; all sources read-only. No writes to ACRS, ERNIE, GitHub or the developer's git clone (no fetch/pull/checkout by default - a "Fetch now" button is a separate, explicit, opt-in action). App-owned local data only: preferences, cached results, avatar.

## 5. Functional requirements

### FR-01 Dashboard
- **Today** and **All items** views (as status-pages): overdue, due today/next work day, blocked, waiting, in progress, next up, done today; tiles with counts; tabs; app/developer/EWCR/status/role/work-type/reconciliation filters.
- Discrepancy summary tile (count by finding code).
- Server-side (or slice-side) paging/sorting/filtering in MudDataGrid; links to the EWCR detail.

### FR-02 ACRS read integration
- My Current Work (all my roles, current role first), Recently Viewed (`tblUserMRV`), Work I'm Associated With; request detail (overview, roles, dates, impacts summary, history notes, milestones timeline, obstacles, deployments, attachment metadata).
- Source-native values kept (no silent translation); a display mapping table for status colours/order (`tblStatus.orderBy`).
- Only documented columns; new columns via the schema guide + review.

### FR-03 Git and GitHub read integration
- **Local clone adapter (primary):** configured repo path(s); `git log --all --grep` / subject match for `EWCR\s*<n>` (tolerant separators), `git branch -a --contains <sha>`, `git merge-base --is-ancestor <sha> origin/master`, merge commit detection, submodule pointer diff in those commits. Read-only commands from an allow-list; no fetch unless the user clicks "Fetch now".
- **GitHub API adapter (secondary, authenticated):** PRs for `EWCR/<n>-*` branches (peer-review PRs), reviews, comments, check runs/workflow runs if CI exists; ETags, pagination, rate-limit headers, permission errors surfaced as `Unauthorized`, never as "not found".
- Exact structured matches first (`EWCR <n>` in subject, branch `EWCR/<n>-`); fuzzy matches are labelled candidates.

### FR-04 Local tracker and evidence
- Read `status-pages/data.json` (read-only in v1); render Today/All items faithfully (same statuses, kinds, links, ACRS chip).
- Evidence links open with the OS (`Launcher`) only when the path is under a configured evidence root and has an allowed extension (`.md`, `.html`, `.txt`, `.png`, `.yaml`, `.csv`); never execute scripts.
- **Future option (v2):** the Workbench owns local work notes (per-user SQLite) and `status-pages` becomes an export target.

### FR-05 Developer profile
- Read the fields in 3.2 for the signed-in user; others' profiles without PII.
- Local avatar: pick image, validate type/size (<= 2 MB, PNG/JPEG), re-encode/resize with **SkiaSharp** to 160 px + 64 px, store under `%LOCALAPPDATA%\EwcrWorkbench\avatar`. Never written to `tblUserNew`.

### FR-06 Reconciliation
- Canonical read model of `SourceObservation`s (source, external id, native value, observed-at, retrieved-at, URL/path, freshness, confidence).
- **Workflow-aware rules** (config per repo: `direct-to-master` (this team) or `pull-request`): e.g. `NO_MATCHING_PR` only applies in `pull-request` mode.
- Unknown/unauthorized/unavailable/stale is never a negative fact.

### FR-07 Unified EWCR detail
Tabs: Overview, ACRS (roles, dates, milestones, history), Local work (tracker item + evidence links), Commits (master ancestry, branches, submodules), Pull requests / reviews (only if any), Deployments (ACRS), Obstacles, Findings. Empty tabs hidden; each tab shows source, last refresh, and "open in source" link.

### FR-08 Search
EWCR number, title words, developer, role, commit SHA, branch, status. Results attributed to their source, paged.

### FR-09 UI/UX
- MudTheme light/dark/**system** (follow Windows theme) with persisted choice; both themes checked for contrast (WCAG AA 4.5:1).
- **Fullscreen on Windows:** F11 toggles `AppWindow` FullScreen presenter; Esc exits; a visible exit button in fullscreen.
- Responsive: compact MudDataGrid on wide windows, cards below ~900 px (mobile-friendly), touch-size targets.
- Skeletons while loading, empty states, per-source "unavailable/stale" badges, keyboard navigation, focus visible, accessible labels, error recovery with retry.
- Visible **Refresh** button (per page and global) and last-refresh time.

### FR-11 Reports and data explorer (ACRS Reports window, improved)

A **Reports** menu option with three parts:

1. **Run a saved ACRS report** - list my reports (`U`), my My Current Work / Associated With layouts (`M`/`A`) and team reports (`O`, grouped by `org`), with description, last run and views. Selecting one parses its `rptDef` (criteria, columns in order with widths, sort) and runs it read-only. The definition is shown in plain words ("System = ERNIE Web, State = Open, Target date from 12/08/2026; sorted by Programmer") so the user knows what they are looking at. ACRS definitions are never modified.
2. **Build a report** - pick fields from the catalog grouped by `rptGrp` (search box, field type icons), add criteria (operators per type: text equals/contains/in list; date from/to/relative "next 7 days"; number range; yes/no), choose sort, run. Save the definition **locally** (app-owned, per user; JSON in `%LOCALAPPDATA%\EwcrWorkbench\reports\`), optionally export/import it as a file to share with the team. Writing back to `tblReportDefs` is out of scope (would be a write).
3. **Data explorer views (pre-built)** over the same data:
   - **By developer** - one row per developer: open requests by role (programmer / peer reviewer / contributor), overdue, due in 7 days, pending peer review, est vs actual programmer hours; expand to that developer's requests.
   - **By status / environment** - counts and lists, ordered by `tblStatus.orderBy`.
   - **By target date / release** - calendar-like grouping per week and per release.
   - **Peer review queue** - requests in `Pending Programming Peer Review` with the reviewer and how long they have waited (from `tblRequestMilestones`).
   - **Aging** - days in the current status, days past target date.
   - **My team today** - what each developer has current-role assignments on.

**Grid behaviour (MudDataGrid):** column filter menus per column type, quick search across visible columns, multi-column sort, **group by** any column (developer, status, environment, programmer, peer reviewer, target week) with group counts/sums, column chooser (show/hide/reorder/resize; widths taken from the ACRS definition when it has them), sticky header, virtualization for large results, row click opens the EWCR detail (FR-07), totals row for numeric columns. Saved **views** (filters + grouping + column layout) per user, stored locally.

**Export:** Excel `.xlsx` of exactly what is shown (visible columns in order, current filters, sort and grouping as outline or a "Group" column), real cell types (dates as dates, numbers as numbers, yes/no), bold frozen header row, AutoFilter, column widths, a second sheet "Report info" (definition in words, run time, source, row count, user). Also CSV. The file is saved through the Windows **Save As** dialog (CommunityToolkit.Maui `FileSaver`), then a plain "exported successfully" message. Memo/long-text fields (`memoFld`) are exported in full but shown truncated with a tooltip in the grid.

**Report engine rules (security and correctness):**
- SQL is built only from catalog fields: each `sqlFldName` expression must pass an **expression allow-list validator** (aliases `r.`, `dt.`, `rl.`, `lkTd.`; bracketed identifiers; `ISNULL`, `IIF`, `CASE`, `DATEDIFF`, `GETDATE()`, `CONVERT`, arithmetic, comparisons, literals) - anything else is rejected and logged; the FROM/JOIN clause is fixed in code (documented in `docs/contracts/acrs-reports.md` after discovery of the join used for `rl`/`lkTd`).
- Criteria values are always **SQL parameters**, never concatenated; field names come only from the catalog.
- Every report runs through the read-only guard inside a rolled-back transaction, with a command timeout and a row cap (default 20,000, configurable, with "result truncated" shown clearly).
- Results are cached per definition + parameters for a few minutes; "Refresh" re-runs.
- Unknown `rptDef` segments are kept and reported ("2 parts of this ACRS report are not supported yet") instead of silently dropped.

### FR-10 Diagnostics
- Source status panel (ACRS, ERNIE, local clone, GitHub API, tracker): ok / slow / unauthorized / unavailable, last success, latency, cache age.
- App version, .NET/WebView2 version, correlation id of the last operation, **"Copy diagnostics bundle"** (sanitized logs + settings without secrets) for bug reports and for AI troubleshooting.

## 6. Logical architecture and boundaries

```
Ewcr.Workbench (MAUI, Windows)      Ewcr.DevHost (Blazor Web App, Interactive Server, localhost)
        |  hosts                                 |  hosts
        +-----------> Ewcr.UI (RCL, MudBlazor) <-+
                          | calls IWorkbenchBackend (contracts only)
            +-------------+--------------+
     InProcessBackend (v1)        HttpBackend (later, optional) --> Ewcr.Api (ASP.NET Core) --+
            |                                                                                 |
            +----------------------> Ewcr.Features (vertical slices, query handlers) <--------+
                                              | ports (interfaces)
                                     Ewcr.Infrastructure (adapters)
                       ACRS SQL | ERNIE SQL | local git CLI | GitHub REST | status-pages file | cache
```

- **v1 (local-first):** the Windows app runs `InProcessBackend` -> slices -> adapters, connecting **as the signed-in Windows user** (Integrated Security). Each developer only sees what their own login may read. No server, no service account, no Kerberos delegation.
- **Later (optional):** `Ewcr.Api` hosts the same slices for Android/browser/central cache; the client switches to `HttpBackend` by configuration. Slices do not change.
- **DevHost:** the same RCL in an Interactive Server app on `https://localhost` with Windows auth - used for Playwright UI checks by agents and humans; optional future browser access.
- No Redis/Kafka/service mesh until measured need.

## 7. AI-friendly architecture (development and troubleshooting by AI agents)

Vertical slices + query CQRS + feature folders are a good fit because an agent can change one use case by reading **one folder**. Make that true in practice:

1. **One slice = one folder** `src/Ewcr.Features/<Area>/<UseCase>/` containing `Query.cs`, `Handler.cs`, `Response.cs`, `Validator.cs`, optional `Endpoint.cs` (API host), and **`SLICE.md`** (purpose, sources and exact columns/commands used, acceptance criteria, known edge cases). Tests mirror it: `tests/Ewcr.UnitTests/<Area>/<UseCase>/`.
2. **Slice template:** `dotnet new ewcr-slice -n GetChangeRequest -a ChangeRequests` creates the folder, test file, `SLICE.md` and DI registration stub, so agents produce identical shapes.
3. **Architecture tests** (ArchUnitNET/NetArchTest) fail the build when: UI references Infrastructure; a slice references another slice's internals; Features reference MAUI/EF entities/HttpClient; anything outside Infrastructure uses `SqlConnection`.
4. **Fakes and recorded fixtures for every source** (`Ewcr.Infrastructure.Fakes`, sanitized JSON under `tests/fixtures/`): the whole app and every test run with `--sources=fake` - agents can develop and reproduce bugs **without DB/GitHub access**.
5. **Headless CLI** `Ewcr.Cli`: `ewcr acrs my-work --json`, `ewcr reconcile 20500 --json`, `ewcr diag` - verify logic and data mapping without the UI; also handy in bug reports.
6. **UI automation:** Playwright against `Ewcr.DevHost` (light/dark, widths 1520/1280/390, fullscreen layout) with screenshots; and against the real MAUI app through WebView2 CDP (`WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222` in a debug build only, `connectOverCDP`).
7. **AI-readable logs:** structured JSON lines to `%LOCALAPPDATA%\EwcrWorkbench\logs\` (rolling, 7 days) with `correlationId`, `slice`, `source`, `durationMs`, `outcome`, sanitized `errorCategory`; the Diagnostics page shows the correlation id so an agent can find the trace.
8. **Explicit results, not exceptions,** for expected outcomes: `SourceResult<T>` with `Ok | Unavailable | Unauthorized | Stale | NotFound`; every response carries `retrievedAt` and per-source status.
9. **Reconciliation scenarios as data:** `docs/features/reconciliation-scenarios.md` table -> table-driven golden tests; a new rule = a new scenario row + test.
10. **Small, conventional code:** files < 300 lines, one public type per file, nullable on, analyzers + `.editorconfig` enforced, `dotnet format --verify-no-changes` in CI, deterministic builds, central package management with lock files.
11. **Docs where agents look first:** `CLAUDE.md` (rules), `docs/architecture/ADR-*.md`, `docs/contracts/<source>.md` (exact columns/commands per source), `SLICE.md` per slice.

## 8. Suggested solution layout

- `src/Ewcr.Workbench/` - MAUI app (Windows): shell, fullscreen service, local-file launcher, WebView2 setup
- `src/Ewcr.DevHost/` - Blazor Web App (Interactive Server) hosting the RCL on localhost
- `src/Ewcr.UI/` - RCL: pages, MudBlazor components, theme, presentation services
- `src/Ewcr.Contracts/` - DTOs and `IWorkbenchBackend`
- `src/Ewcr.Features/` - vertical slices (queries), reconciliation rules, ports
- `src/Ewcr.Infrastructure/` - ACRS/ERNIE SQL, git CLI, GitHub REST, tracker file, cache, read-only guard
- `src/Ewcr.Infrastructure.Fakes/` - fake adapters + fixture loader
- `src/Ewcr.Cli/` - headless commands
- `src/Ewcr.Api/` - optional later host (same slices)
- `tests/Ewcr.UnitTests/`, `tests/Ewcr.IntegrationTests/`, `tests/Ewcr.ArchitectureTests/`, `tests/Ewcr.UiTests/` (bUnit + Playwright), `tests/fixtures/`
- `docs/architecture/` (ADRs, threat model, diagrams), `docs/contracts/`, `docs/features/`
- `.claude/agents/`, `.claude/skills/`, `CLAUDE.md`
- `Directory.Packages.props`, `Directory.Build.props`, `global.json`, `.editorconfig`, `nuget.config` (approved feeds only)

Example slices: `ChangeRequests/GetMyCurrentWork`, `ChangeRequests/GetChangeRequest`, `ChangeRequests/GetChangeRequestTimeline`, `ChangeRequests/SearchChangeRequests`, `Git/FindCommitsByEwcr`, `Git/GetMasterAncestry`, `GitHub/FindPullRequestsByEwcr`, `GitHub/GetPullRequestReviews`, `Tracker/GetTrackerItems`, `Tracker/GetEvidenceLinks`, `Reconciliation/ReconcileEwcr`, `Reconciliation/GetDiscrepancies`, `Profiles/GetMyProfile`, `Dashboard/GetDashboard`, `Diagnostics/GetSourceStatus`, `Reports/GetReportCatalog`, `Reports/GetSavedReports`, `Reports/ParseReportDefinition`, `Reports/RunReport`, `Reports/GetDeveloperWorkload`, `Reports/GetPeerReviewQueue`, `Reports/ExportReport` (local file only), `Reports/SaveLocalReport` (app-owned data).

**Dependency rules:** UI -> Contracts only. Features -> ports + Contracts (no MAUI, EF entities, HttpClient). Infrastructure implements ports. Hosts (Workbench/DevHost/Api/Cli) compose. No shared `Services` dumping ground; no generic repository over EF Core.

## 9. CQRS and data modeling

- **Queries only** against sources: `GetMyCurrentWorkQuery`, `GetChangeRequestQuery`, `GetChangeRequestTimelineQuery`, `FindCommitsByEwcrQuery`, `GetTrackerItemsQuery`, `GetMyProfileQuery`, `ReconcileEwcrQuery`, `GetDashboardQuery`. Each: narrow DTO, validation, `CancellationToken`, timeout, tests.
- **Commands only for app-owned data** (preferences, avatar, cache clear) - a separate `LocalCommands` area; never against sources.
- Direct DI dispatch; no mediator library required.
- EF Core: `AcrsReadDbContext` / `ErnieReadDbContext` with keyless/explicit mappings of the documented columns only, `QueryTrackingBehavior.NoTracking`, `SaveChanges`/`SaveChangesAsync` overridden to throw, projections to DTOs, short-lived contexts, bounded command timeouts. Wide or awkward ACRS reads: parameterised SQL via `SqlClient`.
- **Read-only enforcement (defence in depth):** (1) DB permissions - request `db_datareader` only for the team; (2) `ReadOnlySqlGuard` (port of `acrs-query.ps1`: SELECT/WITH only, banned keyword list) for every raw query; (3) every connection in a transaction that is always rolled back; (4) `ApplicationIntent=ReadOnly` (helps on availability groups); (5) architecture test: no `ExecuteNonQuery`/`ExecuteUpdate`/`ExecuteDelete` outside tests.
- Canonical objects: `EwcrWorkItem`, `SourceObservation`, `CommitEvidence` (sha, subject, author, date, on-master, branches, submodule changes), `PullRequestEvidence`, `LocalWorkEvidence` (tracker item + evidence links), `DeploymentEvidence` (ACRS), `ReconciliationFinding` (code, severity, explanation, source ids, confidence, timestamp).
- Times: ACRS `*GMT` columns are UTC; other ACRS dates are date-only; git dates carry offsets. Store/compare UTC, render local.

## 10. Reconciliation semantics and real example (EWCR 20500, 2026-12-18)

| Source | Observation | Meaning |
|---|---|---|
| ACRS | status `Programming In Progress`, environment `Programming`, my role Programmer (current), target 2026-12-23 | Business workflow active |
| Tracker | status `waiting`/done notes "fully tested", ACRS chip | Developer-reported state |
| Git (master) | commits `fb882d69` "EWCR 20500 - Run Phase III ...", merge `fdbed206`, follow-ups `bf50fbdf`, `9ab274b2`; ancestor of `origin/master` | Code integrated on master (2026-12-18) |
| GitHub PRs | none (direct-to-master workflow) | Expected - not a finding |
| Deployment | ACRS `dateImplemented` empty | Not deployed yet |

**Expected findings:** `MERGED_ACRS_ACTIVE` - "Code is on master since 2026-12-18 but ACRS still says Programming In Progress" (info: the developer may need to move the ticket to peer review); `TRACKER_BEHIND` if the tracker lastUpdate is older than the newest commit. **Never** auto-complete anything.

Rule catalogue (initial): `MERGED_ACRS_ACTIVE`, `ACRS_DONE_NO_COMMIT`, `COMMIT_NOT_ON_MASTER`, `MULTIPLE_EWCR_COMMIT_SETS`, `PEER_REVIEW_PENDING` (ACRS role open), `PR_REVIEW_PENDING` (pull-request mode only), `NO_MATCHING_PR` (pull-request mode only), `CHECKS_FAILED` (if CI exists), `TRACKER_BEHIND`, `DEPLOYMENT_UNVERIFIED`, `SOURCE_UNAVAILABLE`, `SOURCE_UNAUTHORIZED`, `SOURCE_STALE`.

## 11. Backend contract (in-process now, HTTP later)

`IWorkbenchBackend` methods mirror future GET endpoints so the HTTP switch is mechanical:

- `GET /api/v1/my-work`, `GET /api/v1/change-requests?search=&page=`, `GET /api/v1/change-requests/{reqId}`, `.../{reqId}/timeline`, `.../{reqId}/commits`, `.../{reqId}/pull-requests`, `.../{reqId}/tracker`, `GET /api/v1/reconciliation/{reqId}`, `GET /api/v1/reconciliation/discrepancies`, `GET /api/v1/profiles/me`, `GET /api/v1/dashboard`, `GET /api/v1/diagnostics/sources`, `GET /api/v1/reports/catalog`, `GET /api/v1/reports/saved`, `GET /api/v1/reports/{rptId}/run`, `POST /api/v1/reports/run` (ad-hoc definition in the body - read-only query, the only POST, because a definition does not fit a URL), `GET /api/v1/reports/views/developer-workload`, `GET /api/v1/reports/views/peer-review-queue`, `GET /health/live`, `GET /health/ready`.
- When hosted: OpenAPI, ProblemDetails, authorization policies (AD groups), strict input bounds (`reqId` int range, page size <= 200), rate limiting, correlation ids. No raw SQL or paths in parameters.

## 12. Authentication and security

- **v1 (local):** the app runs as the Windows user; SQL via `Integrated Security=true;Encrypt=true;TrustServerCertificate=false`. **Verify** the SQL servers present certificates trusted by managed PCs; if not, `TrustServerCertificate=true` needs an explicit security sign-off (record as ADR).
- **GitHub token (per user):** prefer an org-approved **GitHub App** (later, server); interim per-user fine-grained token (read-only: contents, pull requests, checks, metadata) entered once and stored in **Windows Credential Manager / DPAPI**, never in files, logs or the repo. Check whether the org (EMU) allows fine-grained tokens and SSO authorization.
- **Later API:** Negotiate (Kerberos) Windows auth, AD-group policies, HTTPS; a service identity with read-only SQL rights; avoid double-hop unless delegation is approved. Android: OIDC auth-code + PKCE with the corporate IdP.
- Treat commit messages, PR text, ACRS notes and tracker text as untrusted: render as text (Razor encoding), no `MarkupString` on source content, no HTML from sources.
- Local files: canonicalise paths, allow only configured roots and safe extensions, open via the OS - never execute.
- Logs: no connection strings, tokens, PII (email/phone/AetnaID/notes); redaction enricher; diagnostics bundle sanitised.
- Dependencies: NuGet audit on, lock files, approved feeds only, Dependabot/renovate equivalent if allowed, licence review (section 15.2).
- **Repository hygiene:** server names, schemas, screenshots with client data and real fixtures must not be pushed to a public/personal repo. Keep the repo **private in the corporate GitHub org**; put server names in `appsettings.Local.json` (git-ignored) with a committed `appsettings.Example.json`.
- Threat model (STRIDE) per source in `docs/architecture/threat-model.md`; check against OWASP ASVS (desktop-relevant parts).

## 13. Performance and reliability targets (to be measured)

Startup < 3 s; cached dashboard < 500 ms; ACRS/ERNIE query p95 < 1 s; local git evidence < 1 s for one EWCR; full reconciliation p95 < 3 s; search p95 < 2 s.
Async I/O, `HttpClientFactory`, connection pooling, bounded concurrency per source, pagination, MudDataGrid `ServerData`, virtualization, `HybridCache` TTLs (ACRS 5 min, git 1 min, GitHub 10 min with ETags), per-source timeouts and circuit breakers, partial results when one source fails, stale data labelled stale.

## 14. Observability and troubleshooting

OpenTelemetry traces/metrics/logs for SqlClient, HttpClient, git CLI calls and reconciliation spans; every user action gets a correlation id shown in the UI. Exporters: local JSON file (always) + console in debug; OTLP to an approved collector only after infrastructure review. Health/diagnostics never expose connection strings.

## 15. Packaging and packages

### 15.1 Windows packaging
- **Team build (v1):** `dotnet publish -f net11.0-windows10.0.19041.0 -c Release -p:WindowsPackageType=None -p:WindowsAppSDKSelfContained=true -p:SelfContained=true -r win-x64` -> zip of the output folder containing `Ewcr.Workbench.exe`. Requirements: Windows 11 x64, WebView2 Runtime (in-box on Windows 11). Sign the exe with the corporate code-signing certificate if available (SmartScreen/AppLocker).
- **Optional:** signed MSIX via corporate distribution (Intune/Company Portal) when IT approves; adds clean install/upgrade.
- Distribution channel (team share / GitHub release in the corporate org) to be approved.

### 15.2 Package suggestions (verify current versions and licences on nuget.org, pin centrally)

| Purpose | Package | Licence note |
|---|---|---|
| UI | `MudBlazor` 9.16.0 | MIT |
| MAUI | `Microsoft.Maui.Controls`, `Microsoft.AspNetCore.Components.WebView.Maui`, `CommunityToolkit.Maui` | MIT |
| Data | `Microsoft.EntityFrameworkCore.SqlServer`, `Microsoft.Data.SqlClient` | MIT |
| Resilience / cache | `Microsoft.Extensions.Http.Resilience`, `Microsoft.Extensions.Caching.Hybrid` | MIT |
| GitHub | typed `HttpClient` or `Octokit` (GitHub's official .NET client) | MIT |
| Telemetry | `OpenTelemetry.Extensions.Hosting`, `OpenTelemetry.Instrumentation.Http`, `OpenTelemetry.Instrumentation.SqlClient` (check maturity), `OpenTelemetry.Exporter.OpenTelemetryProtocol` | Apache-2.0 |
| File logs | `Serilog.Extensions.Logging` + `Serilog.Sinks.File` + `Serilog.Formatting.Compact` (or a small custom JSON file logger) | Apache-2.0 |
| Images | `SkiaSharp` | MIT - **avoid ImageSharp** (split licence: commercial above a revenue threshold) |
| Excel export | `ClosedXML` (on top of Microsoft's `DocumentFormat.OpenXml`) - or `DocumentFormat.OpenXml` directly | MIT - **avoid EPPlus 5+** (commercial licence) |
| Save As dialog | `CommunityToolkit.Maui` `FileSaver` | MIT |
| Mapping (optional) | `Riok.Mapperly` (source generator) or hand mapping | Apache-2.0 - **avoid AutoMapper** (now commercial) |
| Validation | DataAnnotations / small validators per slice | **avoid MediatR** (now commercial) - not needed |
| Tests | `xunit.v3`, `bunit`, `Shouldly`, `NSubstitute`, `WireMock.Net`, `Microsoft.Playwright`, `Microsoft.AspNetCore.Mvc.Testing`, `TngTech.ArchUnitNET.xUnit` or `NetArchTest.Rules` | MIT/Apache - **avoid FluentAssertions v8** (commercial) |
| Analyzers | built-in .NET analyzers (`AnalysisLevel=latest-recommended`), `Meziantou.Analyzer`, `Roslynator.Analyzers` | MIT |

## 16. Testing and acceptance gates

- Unit: EWCR matching (all separator variants), status mapping, identity mapping, every reconciliation rule (table-driven scenarios), read-only guard (must refuse INSERT/UPDATE/EXEC/...).
- Integration: SQL mappings against a **local SQL Server/LocalDB with sanitised schema-compatible fixtures** (generated from ACRS-SCHEMA.md); git adapter against a temporary test repository built by the test; GitHub adapter with WireMock recordings (pagination, 403 rate-limit, 401, 404).
- Contract: DTO snapshots; `IWorkbenchBackend` in-process vs HTTP parity (when the API exists).
- Architecture: dependency rules (section 8), no write APIs.
- UI: bUnit components; Playwright on DevHost: light/dark/system, 1520/1280/390 px, keyboard navigation, loading/empty/error/unavailable states, screenshots reviewed.
- Security: no secrets/PII in logs (log scan test), malicious commit/PR text rendered harmlessly, local-file allow-list, token never written to disk in plain text.
- Performance: startup and p95 checks on a managed PC.
- **Definition of done:** acceptance criteria met; slice + `SLICE.md`; unit/integration/architecture tests green; light/dark screenshots checked; logging and failure behaviour present; docs updated; clean build with warnings as errors; packaged build runs on a second team PC. Compiling alone is not done.

### 16.1 Mock data package (ships with the repo as `tests/fixtures/`)

Source: `C:\Users\N687914\Documents\ewcr-workbench\mock-data\` (generated by `generator\New-MockData.ps1`, deterministic, **no real data**,
mock EWCRs 90001-90160, anchor date 2026-12-18 injected through `TimeProvider`). Contents:

- `sql\` - LocalDB databases `EwcrMockAcrs` and `EwcrMockErnie` with **schema-compatible** tables (same names, types, sizes as ACRS/ERNIE),
  seeded with 14 invented people and 160 requests, assignments, dates/hours, milestones, history, the report catalog (~50 fields incl.
  calculated ones and 3 deliberately invalid expressions) and ~16 saved reports in the real `rptDef` format; `Invoke-MockDb.ps1 -Create|-Drop`.
- `json\` - the same data for the fake adapters; `status-pages\` tracker data; `github\` recorded REST responses (incl. 403 rate limit, 401,
  pagination); `git\New-MockRepo.ps1` builds a throwaway repo with every EWCR commit-message variant, merges and an off-master branch.
- `expected\` - golden results (My Current Work, counts, by-developer, by-status, peer-review queue, every saved report's rows and columns,
  validator verdicts, reconciliation findings).
- `scenarios\reconciliation-scenarios.md` - one row per rule.
- `tests\TEST-CASES.md` - the numbered test catalog (unit, integration, architecture, bUnit, Playwright) and the required `data-testid`s;
  `tests\playwright\` - example C# Playwright tests.

Edge cases are deliberate: duplicate display name "Chris Lee", accents/apostrophes/hyphens, NULL dates, weekend due dates, a 175-char
description, a 20,000-char memo, HTML/SQL-injection text, a request with no assignment, an implemented request, unknown report segments.

### 16.2 Three test modes (every agent uses them)

| Mode | How | Used for |
|---|---|---|
| **Fake** | `--sources=fake` (Workbench, DevHost, Cli) -> JSON fixtures | Daily development, unit/bUnit tests, Playwright, demos without DB access |
| **LocalDB integration** | `Invoke-MockDb.ps1 -Create`, connection strings to `(localdb)\MSSQLLocalDB` | Real SQL for the report engine, EF/SqlClient mappings, timeouts, row caps |
| **Live read-only** | the developer's own login against ACRS / ERNIE_DevV4_2 | Final verification of a slice; never in CI |

### 16.3 Required tests for every slice (agent rule)

A slice is not done without: unit tests from TEST-CASES.md for its logic; an integration test against LocalDB (if it reads SQL) that matches
the golden file; a bUnit test for each component it adds; and **Playwright browser tests** on `Ewcr.DevHost --sources=fake` for every screen it
touches - **light and dark, 1520/1280/390 px** - including MudDataGrid **filters per column type, quick search, multi-sort, group by
developer, column chooser, saved views, Excel/CSV export (download intercepted and the file opened with ClosedXML in the test)**, keyboard
navigation, an axe-core accessibility scan, and source-unavailable states. Every interactive element has a `data-testid` (catalog lists them).
Screenshots go to `artifacts/screenshots/<test>/<theme>-<width>.png` and are attached to the hand-off report.

## 17. Claude Code multi-agent orchestration

Claude Code is the development tool, not a runtime dependency.

| Agent | Model | Responsibility | Artifact |
|---|---|---|---|
| Orchestrator | Opus | Backlog, ADRs, task files, integration, verification, commits/pushes (human-approved) | Approved tasks, verified merges |
| Legacy Analyst | Sonnet | ACRS/ERNIE schemas (read-only), screenshots, status-pages format | `docs/contracts/*.md`, sanitised fixtures |
| Slice Implementer | Sonnet | One vertical slice at a time from a task file (template, handler, SLICE.md, tests) | Green slice + report |
| Git/GitHub Agent | Sonnet | Git CLI adapter, GitHub adapter, matching rules | Adapters + recorded tests |
| UI Agent | Sonnet | RCL pages, MudBlazor, themes, fullscreen, responsive | Screens + Playwright screenshots |
| Security Reviewer | Sonnet (read-only) | Threat model, secret handling, read-only enforcement review | Findings list |
| Adversarial Verifier | Sonnet (read-only) | Tries to disprove each "done" claim (tests, screenshots, logs) | Verdict per claim |

### Operating rules
1. Read this document, `CLAUDE.md`, the ADRs and the slice's `SLICE.md`/task file before editing.
2. Discovery before code; never invent columns, commands or credentials; uncertain facts go to "open questions".
3. One slice per agent run, in its own git worktree; shared composition files (DI registration, `Directory.Packages.props`) only by the orchestrator.
4. Develop against fakes; real-source checks only through the read-only CLI/integration tests with the developer's own login.
5. Never write to ACRS, ERNIE, GitHub or the developer's main clone; no `git fetch/pull/push` by agents except the orchestrator's approved pushes.
6. No new packages without orchestrator + human approval (licence + vulnerability check).
7. Hand-off report: files changed, tests run with counts, screenshots, risks, open questions. The orchestrator verifies (build, tests, screenshots, diff) before accepting.
8. Budget: small task files, one robot/UI run at a time, resume a stopped agent instead of restarting; stop agents once their report is in.
9. Human approval for security-sensitive changes, packaging/distribution and pushes.

### Suggested `CLAUDE.md` policies
.NET 11 / C# 15 / MudBlazor 9.16.0 pinned; nullable + analyzers + warnings as errors; UI has no SQL/git/GitHub logic; all source access through adapters behind ports; slices own handler/DTO/validation/tests/SLICE.md; no migrations, no write endpoints, no `SaveChanges`; every external call has cancellation, timeout and a `SourceResult`; unknown is not false; no completion claim without test/screenshot evidence; never log secrets/PII.

### Skills to add (`.claude/skills/`)
`/new-slice <Area> <UseCase>` (template + checklist), `/verify-slice <UseCase>` (build, tests, architecture tests, report), `/ui-check <Page>` (Playwright on DevHost: light/dark, 1520/1280/390, fullscreen layout, screenshots), `/source-discovery <source>` (read-only schema/command inventory into `docs/contracts`), `/diag <correlationId>` (find the trace in local logs).

## 18. Delivery phases and acceptance criteria

| Phase | Scope | Exit gate |
|---|---|---|
| 0. Discovery (mostly done) | Section 3 facts; remaining open questions; ADRs 001-006 (local-first hosting, commit-first evidence, read-only enforcement, identity mapping, packaging, GitHub token) | ADRs approved |
| 1. Foundation | Solution skeleton, MAUI shell, DevHost, RCL theme (light/dark/system), fullscreen, fakes, CLI, logging, architecture tests, CI build | App + DevHost start on fakes; Playwright screenshot of the shell in both themes |
| 2. ACRS + profile | My Current Work, request detail, timeline, profile (real, read-only) | My real queue matches ACRS My Current Work |
| 3. Local git + tracker | Commits/ancestry from the local clone; tracker items + evidence links | EWCR 20500 shows its 4 commits on master and its tracker card + links |
| 4. Reconciliation + dashboard | Rules, findings UI, Today/All items dashboard, search | Scenario table green; 20500 shows `MERGED_ACRS_ACTIVE` |
| 4b. Reports + data explorer | Report catalog, saved ACRS reports (parse + run), report builder, developer/status/date/peer-review views, grouping, saved views, Excel/CSV export | Report 839 "ERNIE Web Target Date" returns the same rows and columns as in ACRS; By-developer view matches ACRS counts; exported .xlsx opens with typed cells, header, AutoFilter and a Report-info sheet |
| 5. GitHub API (if token approved) | PRs/reviews/checks for peer-review branches | Recorded + live check on one review PR |
| 6. Hardening + packaging | Security review, performance, diagnostics bundle, unpackaged build, install on 2nd PC | Acceptance targets met; teammate runs the zip |
| 7. Optional | Hosted API, Android, browser host, Workbench-owned notes | Separate approval |

**Estimate:** about 6-10 weeks part-time for one developer with Claude Code (local-first removes the server/approval long pole); depends on access and approvals. Not a commitment.

## 19. First milestone: EWCR 20500 end to end (read-only)

1. Start the Windows app as the signed-in developer (no server).
2. Read EWCR 20500 from ACRS (request, my role, dates, milestones).
3. Read its tracker item and evidence links from `status-pages`.
4. Find its commits in the local clone; prove they are on `origin/master` (ancestry), list submodule changes.
5. (If a token is configured) look for peer-review PRs on `EWCR/20500-*`.
6. Reconcile and show findings with evidence and timestamps.
7. Render the EWCR detail in light and dark, normal and fullscreen; Playwright screenshots via DevHost.
8. Show one forced source failure (e.g. ACRS unreachable) as "unavailable", with partial results and a correlation id in the log.
9. Unit, integration (fixtures), architecture and UI tests green.
10. Publish the unpackaged build and run it on a second Windows 11 PC.

## 20. Open questions and decisions required

1. Is `ACRSDevDb / DACRST000` the ACRS system of record, or a refreshed copy (how often)?
2. Do teammates have read access to ACRS and ERNIE_DevV4_2 with their own Windows logins? Can the team get `db_datareader`-only grants?
3. Format of `tblUsers.loginName` (with or without `AETH\`), and does `tblUserNew.UserName` equal the Windows login?
4. Which ERNIE profile fields may be shown to other developers (PII policy)?
5. GitHub: which token type does the org (EMU) allow for read-only API access - GitHub App, fine-grained PAT with SSO, or none? Is there CI (Actions/check runs) worth showing?
6. Is HTTPS to `github.com` git endpoints still blocked (git currently uses SSH)? Is `api.github.com` allowed with a token?
7. Code-signing certificate for the exe/MSIX; approved distribution channel (team share, corporate GitHub release, Intune).
8. Should the Workbench eventually own local work notes (replacing status-pages), or stay a reader?
9. Is browser access a real requirement (DevHost -> hosted web app), or only an internal testing host?
10. Android: real requirement or future extensibility (needs hosted API + OIDC + MDM)?
11. Where should the repo live: private in the corporate GitHub org (recommended) rather than a personal account?
12. Reports: which tables do the `rl.` and `lkTd.` aliases join to in ACRS's own report SQL (needed for the fixed FROM/JOIN), and may the Workbench show other teams' `O` reports to every developer?
13. Should locally built reports ever be shared centrally (would need an app-owned table - a separate write approval), or is file export/import enough?

## 21. Official reference documentation

- MAUI Blazor Hybrid + Blazor Web App (shared RCL): https://learn.microsoft.com/en-us/aspnet/core/blazor/hybrid/tutorials/maui-blazor-web-app
- Blazor render modes: https://learn.microsoft.com/en-us/aspnet/core/blazor/components/render-modes
- MAUI Windows unpackaged deployment: https://learn.microsoft.com/en-us/dotnet/maui/windows/deployment/publish-unpackaged-cli
- Windows App SDK windowing (AppWindow, FullScreen presenter): https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/windowing/windowing-overview
- WebView2 remote debugging / automation: https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/remote-debugging
- What's new in C# 15 / .NET 11: https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/ and https://learn.microsoft.com/en-us/dotnet/core/whats-new/
- MudBlazor: https://www.nuget.org/packages/MudBlazor and https://mudblazor.com/getting-started/installation
- EF Core no-tracking / raw SQL: https://learn.microsoft.com/en-us/ef/core/querying/tracking and https://learn.microsoft.com/en-us/ef/core/querying/sql-queries
- HybridCache: https://learn.microsoft.com/en-us/aspnet/core/performance/caching/hybrid
- HTTP resilience: https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience
- Windows Authentication in ASP.NET Core: https://learn.microsoft.com/en-us/aspnet/core/security/authentication/windowsauth
- SqlClient integrated auth and encryption: https://learn.microsoft.com/en-us/sql/connect/ado-net/sql/authentication-sql-server
- GitHub REST (pulls, commits, checks, rate limits): https://docs.github.com/en/rest
- OpenTelemetry .NET: https://opentelemetry.io/docs/languages/dotnet/

---

**Instruction to the coding agent:** read this document, the files in section 3 and the mock data package (16.1). Work in **fake mode** first and
prove every feature with the tests in `tests/fixtures/tests/TEST-CASES.md` (unit, LocalDB integration, bUnit, **Playwright browser tests in light
and dark at 1520/1280/390**); report test counts and screenshots at every hand-off. Produce: (1) a short discovery delta (what is still unknown or changed since 2026-12-18), (2) ADRs 001-006, (3) the solution skeleton of Phase 1 running on fakes with light/dark screenshots, (4) a prioritised slice backlog with task files. Do not connect to real sources before ADR-003 (read-only enforcement) is approved; then build the EWCR 20500 milestone (section 19).
