/* ============================================================================
 * apps/common/metering_strings.js — every user-facing string of the free tier
 *
 * Metering phase 3 (OD brief v1.1 of 19 Nov 2026, §2). **Every word here is
 * CD's** (Charter §2.3), placed verbatim from CD's note to D1Dev of 19 Nov 2026
 * (ebono_governance/mailbox/inbox_od/2026-11-19_mailbox_cd_d1dev_metering_strings_v1_0.md,
 * released GE 00:18). Keyed by S-number, as OD's note to CD of 19 Nov numbers
 * them; the dotted keys are CD's own.
 *
 * Marked:
 *   [AD]      sighted by AD before it reaches users (CD's note §3): S1.body,
 *             S7.body, S9.body. Listed in AD_SIGHTING below.
 *   hidden    the top-up offer (S7.topup, S7.topup_button): written now,
 *             shown only when the paid half is live.
 *   UNFILLED  text CD has not written. One such string: the Ebonis form of
 *             the banner, which only the 'ebonis' display setting needs.
 *
 * Placeholders: {pct} {reset_date} {terms_version} {email} {project} {my_pct}
 * {pack_aud} {bought_pct} {expiry_date}. Filled by apps/common/metering.js;
 * what each is read from is recorded in the phase 3 and B3 returns.
 *
 * S17–S20 and the changed S7 (the paid tier, 26 Nov 2026) are CD's, placed
 * verbatim from CD's handoff to OD of 26 Nov
 * (ebono_research/26_18_BIL/handoffs/2026-11-26_handoff_cd_od_paid_tier_answers_v1_0.md §3).
 * {topup_aud} is no longer used. S19 and S7's top-up line show only while
 * /v1/account says top-ups are enabled.
 *
 * These strings reach users only at free-tier go-live (CD's gate, seat file
 * §2); beta shows them to the trial users.
 * ============================================================================ */

window.ARTIE_STRINGS = {
  // S1 — signed out: an LLM-using app is opened without sign-in
  S1: {
    heading:     'Sign in to continue',
    body:        'This tool uses an AI model, so it needs an account. We\'ll email you a code to sign in. There\'s no password to remember.', // [AD]
    email_label: 'Email address',
    button:      'Email me a code',
  },
  // S2 — the Terms, at first sign-in (terms_required)
  S2: {
    heading:      'Before you start',
    body:         'Please read and accept our Terms of Service and Privacy Policy. They explain how your allowance works, what happens to the files you upload, and how to cite the tool in your work.',
    checkbox:     'I have read and accept the Terms of Service and the Privacy Policy (version {terms_version}).',
    link_terms:   'Terms of Service',
    link_privacy: 'Privacy Policy',
    button:       'Accept and continue',
  },
  // S3 — new Terms (terms_version_mismatch); checkbox, links and button as S2
  S3: {
    heading: 'Our terms have changed',
    body:    'We\'ve updated our Terms of Service and Privacy Policy to version {terms_version}. Please read and accept them to keep using the tools.',
  },
  // S4–S6 — the banner: normal, at 80%, at 95%
  // AD's brief to D2Dev of 3 Dec 2026, §2 row 5 (CD accepted 7 Dec): the banner names its app.
  S4: { text: '{app}: {pct}% of this month\'s allowance used · resets {reset_date}' },
  S5: { text: '{app}: {pct}% of this month\'s allowance used · resets {reset_date}. You\'re getting close to the limit.' },
  // AD's brief to D2Dev of 2 Dec 2026, §4 (CD accepted 7 Dec): the old ending, "New
  // requests pause when it reaches 100%", isn't what happens.
  // Row 5: the running-task sentence is true only where an app charges as it
  // goes (sanzognie, gioianie); where a task's cost is held before it starts
  // (pluralitie, CorRes), the banner says only that new tasks don't start.
  S6: { text: '{app}: {pct}% of this month\'s allowance used · resets {reset_date}. At 100%, new tasks don\'t start. A task already running stops, and keeps what it has finished.' },
  S6_held: { text: '{app}: {pct}% of this month\'s allowance used · resets {reset_date}. At 100%, new tasks don\'t start.' },
  // S7 — the stop: the project's allowance won't hold this task (402
  // allowance_exhausted, scope project). The headline is CD's D3 line (CD
  // close of 20 Nov 2026, D3; AD-sighted), with the app named by {app} (AD's
  // brief to D2Dev of 1 Dec 2026, item 10, ruling 2.1.5). CD accepted 7 Dec: the app's
  // name in the headline. The body is D3's first sentence; D3's second, the
  // "safe" sentence, is shown only when the stop kept finished work, where
  // it is true (ruling 2.1.1).
  S7: {
    heading:      'There isn\'t enough of your allowance left for this {app} task.',      // CD, 4 Dec, D3
    body:         'Your allowance resets on {reset_date}.',
    safe:         'Everything you\'ve already finished is safe.',               // [AD] D3; only when something was kept
    partial_link: 'Download a record of the task so far',                     // OD notice of 19 Nov; only when a task kept something
    topup:        'Need more now? Top up, from A$10.',                       // CD, 4 Dec, D3; shown only while top-ups are enabled
    topup_button: 'Top up',                                                   // CD, 4 Dec, D2; opens S19
    team:         'Working with a team or an institution? Contact us.',
  },
  // S8 — the stop: the member's share is used (402 allowance_exhausted, scope member)
  S8: {
    // AD's brief to D2Dev of 2 Dec 2026, §2 row 2: every stop line names its app. CD accepted 7 Dec.
    heading: 'You\'ve reached your share of this project, so this {app} task can\'t go on.',
    body:    'This project still has allowance this month, but the share set for you has been used. Ask the project\'s owner to raise your share, or continue after {reset_date}.',
  },
  // S9 — the capacity message (503 service_at_capacity)
  S9: {
    heading: 'The service is at capacity',
    body:    'This isn\'t your allowance. It\'s shared service capacity, and it is full for the moment. Your allowance is untouched. Please try again later. If you need access sooner, contact us.', // [AD]
  },
  // S10–S15 — one sentence each
  S10: { text: 'Your account is suspended. If you think this is a mistake, contact us.' },
  S11: { text: 'Your email address isn\'t confirmed yet. Sign in again and enter the code we send to {email}.' },
  S12: { text: 'You don\'t have a project yet. Contact us and we\'ll set one up.' },
  S13: { text: 'You\'re not a member of this project. Ask its owner to add you, or switch to one of your own projects.' },
  S14: { text: 'We can\'t reach our sign-in service right now. Your account is fine. Please try again in a few minutes.' },
  S15: { text: 'This service isn\'t quite ready. Please try again later, or contact us.' },
  // S27 — a verified identity with no account, while the host has closed new
  // accounts (403 new_accounts_closed; OD's brief amendment 2 of 31 Dec 2026,
  // §0.1). PROVISIONAL: CD sets this wording (Charter §2.3). The words carry
  // the human half's instruction of 31 Dec 2026 (about 17:16), after the step
  // 0a check on beta: send the stranger to the live version. metering.js makes
  // "edu.ebono.au" a link to https://edu.ebono.au/, in S27 only.
  S27: { text: 'Beta is closed to new researchers for now. Please use the live version at edu.ebono.au.' },
  // S16 — the account panel
  S16: {
    title:        'Your account',
    projects:     'Your projects',
    // CD's handoff of 4 Dec, D2: the share once, as the person's own allowance.
    project_line: '{project}',
    my_use:       'Your allowance this month: {my_pct}% used.',
    default_project: 'My {app} project',                                      // in place of "Standard"
    signout:      'Sign out',
  },
  // S17 — a project with no allowance this month and no bought use
  // (replaces "100% of 0 used")
  // CD, 8 Dec 2026 (GE in the CD seat, trace): "Top up your allowance." in
  // place of "Contact us to get started."; a button to S19 while top-ups are on.
  S17: { text: 'This project has no allowance this month. Top up your allowance.' },
  // S18 — which project a run charges, shown before the run.
  // CD accepted 7 Dec (OD close of 3 Dec 2026, D6; AD's brief to D2Dev v1.1, §3 row 16):
  // the allowance is per person, as the code is, so "{project}'s allowance" is
  // wrong. CD rewords it; the model is not changed.
  S18: {
    text:           'This run belongs to {project}.',                         // CD, 4 Dec, D2
    change_project: 'Change project',
  },
  // S19 — the purchase screen, from S7's Add use and the account panel
  S19: {
    heading:   'Add use to this project',
    body:      'Choose a pack. It\'s added to {project} and used after this month\'s free allowance. Bought use lasts 12 months.',
    pack:      'A${pack_aud} (including GST)',
    button:    'Continue to payment',
    done:      'Thank you. A${pack_aud} of use has been added to {project}.',
    cancelled: 'No payment was taken.',
    // CD, given by Geoff in chat as CD's human half, 26 Nov 2026
    failed:    'Your transaction has not been processed. Please try again later.',
  },
  // S20 — the banner once the free allowance is used and bought use remains
  S20: { text: 'This month\'s free allowance is used. Bought use: {bought_pct}% remaining · lasts until {expiry_date}' },
  // S21 — a task ended by a server restart (code interrupted_by_restart; OD's
  // restart-sweep brief of 25 Nov 2026, §3.4). CD, given by Geoff in chat as
  // CD's human half, 26 Nov 2026.
  // AD's brief to D2Dev of 2 Dec 2026, §2 row 2: every stop line names its app. CD accepted 7 Dec.
  S21: { text: '{app} stopped because our service restarted. Please start the task again.' },   // CD, 4 Dec, D7
  // S22 — a free project's typology is over the concept limit (402
  // free_concept_limit from sanzognie; shown by gioianie after Phase 1).
  // AD's draft, brief to D2Dev of 2 Dec 2026 §4 (CD accepted 7 Dec); it replaces
  // Geoff's wording of 1 Dec. {nn} is the typology's number of concepts,
  // {limit} the server's limit, {app} the app showing it.
  // S23 — gioianie's notice after Phase 1 (AD's brief to D2Dev of 3 Dec 2026,
  // §2 row 7, AD's draft, CD accepted 7 Dec): it describes the next step without
  // speaking for another app. {limit} is the server's limit.
  S23: { text: 'Your typology has {nn} concepts. Coding is free for up to {limit}; above that, you\'ll need to top up.' },
  S22: { text: '{app}\'s free limit is {limit} concepts; your typology has {nn}. Merge or remove concepts to come within it, or top up your allowance to code with all {nn}.' },
  // S24 — the user log (OD's brief to D2Dev of 9 Dec 2026, §4.3.5). **D2Dev's
  // placeholder words, not CD's yet:** listed in D2Dev's return for CD. Beta
  // only until a Promotion Record carries them.
  S24: {
    link:        'My log',
    title:       'Download your log: every file this tool and you have handed each other, and your own notes.',
    note_label:  'Add a line to your log:',
    note_button: 'Add',
    note_saved:  'Added to your log.',
    note_failed: 'That line was not added. Try again.',
  },

  // S25 — taking everything away (OD's brief to D2Dev of 13 Dec 2026, §5,
  // item 7). **PLACEHOLDER WORDING, pending CD.** Listed in D2Dev's return.
  S25: {
    button: 'Download everything of mine',
    title:  'One archive of everything ArtieEd keeps of your work, with your account history. It opens without ArtieEd.',
    failed: 'The download did not start. Try again.',
  },

  // S26 — deleting one's data (OD's brief to D2Dev of 13 Dec 2026, §6 outcome
  // 1). **PLACEHOLDER WORDING, pending CD.** Listed in D2Dev's return.
  S26: {
    button:  'Delete my data',
    // The retention statement, AD's interim wording with OD's two additions
    // (the page rebuild brief, §3). PLACEHOLDER WORDING, pending CD.
    confirm: 'Delete your data from ArtieEd?\n\nDeleting your data protects your privacy. It removes your research from Ebono\'s systems: your uploads, analyses, log and any feedback you sent us from the page. After deletion, neither Ebono nor any language model we use can reach it through our tools.\n\nTwo exceptions. Backups taken before maintenance keep a copy for up to 30 days. Text you sent to a language model while using our other tools is held by that model\'s provider under its own terms.\n\nYour account, sign-in, purchases and charges are kept. They name no analysis.\n\nDownload everything of yours before you delete it. Deleting cannot be undone.',
    done:    'Your data has been deleted. Your account is as it was.',
    running: 'An analysis of yours is still running. Delete your data when it has finished.',
    failed:  'Your data was not completely deleted. Try again.',
  },

  // Text CD has not written. Marked so a reader sees it is not copy.
  UNFILLED: {
    // The banner when allowanceDisplay is 'ebonis' (phase 3 brief §2). CD's
    // option A needs no such string; this exists so the setting can be
    // switched and seen (§5), and is listed in the return for CD.
    S4_ebonis: '[S4, Ebonis form — CD] {remaining} of {allowance} Ebonis left · resets {reset_date}',
  },
};

// The strings AD sights before they reach users (CD's note §3).
window.ARTIE_STRINGS_AD_SIGHTING = ['S1.body', 'S7.heading', 'S7.safe', 'S9.body'];
