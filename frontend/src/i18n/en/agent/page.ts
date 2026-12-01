/**
 * English: the Agent page and panel frame. The panel header, the page
 * header, the sidebar of conversations, the "Sees" line, the start and
 * empty states, the sharing confirmation, open work, the agent's
 * palette commands and its toasts.
 */

const page = {
  panel: {
    label:           'Agent panel',
    resize:          'Resize agent panel',
    switch:          'Switch conversation',
    newConversation: 'New conversation',
    recent:          'Recent',
    openPage:        'Open in the Agent page (G A)',
    openPageLabel:   'Open in the Agent page',
    close:           'Close (Ctrl+.)',
    closeLabel:      'Close agent panel',
  },

  conversation: {
    untitled:      'New conversation',
    titleField:    'Conversation title',
    actions:       'Conversation actions',
    agentRemoved:  'Agent removed',
    noMessages:    'no messages',
    sharingPaused: 'Context sharing paused',
    archived:      'This conversation is archived.',
    restore:       'Restore',
  },

  sidebar: {
    title:           'Agent',
    newConversation: 'New conversation',
    search:          'Search conversations',
    pinned:          'Pinned',
    recent:          'Recent',
    archived:        'Archived',
    agents:          'Agents',
    nothingMatches:  'Nothing matches.',
    allPinned:       'Everything here is pinned.',
    noneYet:         'None yet in this vault.',
    nothingArchived: 'Nothing archived.',
    newWith:         'New conversation with {name} · {status} · {limits}',
    connect:         'Connect an agent in Settings',
    footer:          '{count} conversation | {count} conversations',
  },

  head: {
    agentTitle: '{name} · {status} · {limits}',
  },

  status: {
    disconnected: 'disconnected',
    connecting:   'connecting',
    connected:    'connected',
    degraded:     'degraded',
    expired:      'expired',
    revoked:      'revoked',
  },

  protocol: {
    provider:      'Model provider ({mode}): streamed replies, functions you approve',
    mcp:           'MCP only: checks for messages',
    bridgeStreams: 'Bridge: live messages, streamed replies',
    bridge:        'Bridge: live messages',
  },

  modes: {
    local:  'local',
    remote: 'remote',
  },

  sees: {
    label:       'Sees',
    notShared:   'Not shared with the agent',
    notUpdated:  'not updated',
    pausedTitle: 'The agent cannot read this window while sharing is paused',
    sharing:     'Sharing',
    paused:      'Paused',
    hintNew:     'New conversations share the view; pause it once the conversation exists',
    hintOn:      'The agent reads what this window shows, by reference. Click to pause.',
    hintOff:     'Sharing is paused: the agent cannot read this window. Click to share.',
  },

  start: {
    ask:            'Ask {name}',
    title:          'New conversation',
    theModel:       'the model',
    providerLocal:  'Phantom calls {model} on your machine or network.',
    providerRemote: 'Phantom calls {model} over the internet.',
    providerNote:   'Before the first message you see exactly what it receives; anything beyond reading waits for your approval.',
    connected:      'Connected now.',
    queued:         'Not connected: your messages wait in the queue and send when it connects.',
    limits:         '{limits}.',
    seesSelf:       'It reads objects by reference, never bodies. Mention them with {code} or attach them from any menu.',
    sees:           'It sees {what}, by reference, never bodies. Mention objects with {code} or attach them from any menu.',
  },

  empty: {
    title:        'No agent works in this vault yet',
    body:         'An agent talks with you here, sees what you are looking at by reference and acts through the same services you use, within the grants you give it.',
    connect:      'Connect an external agent',
    connectBody:  'Create a token with the Bridge grants in Settings → Connections, then point your agent (Claude Code, Codex, your own client) at Phantom.',
    createToken:  'Create a token',
    provider:     'Add a model provider',
    providerBody: 'Talking to a model directly from Phantom comes in a later phase.',
    readMore:     'Read more',
  },

  share: {
    aria:             'What {name} will receive',
    sensitive:        'Sensitive references attached',
    local:            'Local',
    leaves:           'Leaves this machine',
    context:          'Context',
    thisWindow:       'This window',
    masked:           ', credentials masked',
    nothing:          'Nothing from this window',
    attached:         'Attached',
    notGranted:       ' · not granted',
    sensitiveRef:     ' · sensitive',
    noRefs:           'No references',
    functions:        'Functions',
    functionsLine:    '{offered} it may call; {ask}',
    waitApproval:     '{count} wait for your approval | {count} wait for your approval',
    allReadOnly:      'all read-only',
    confirmSensitive: 'Confirming also approves sending the {count} sensitive reference above. | Confirming also approves sending the {count} sensitive references above.',
    sendWith:         'Send with them',
  },

  evidencePanel: {
    aria:     'Evidence: {count} objects, {missing} cited but not found',
    count:    'Evidence · {count}',
    title:    'Evidence',
    lead:     'Everything this conversation rests on: what the replies cite, checked against the vault, and what you attached.',
    missing:  'cited, not in this vault',
    cited:    'cited {count}×',
    attached: 'attached by you',
  },

  openWork: {
    aria:     '{count} open: tasks and approvals',
    count:    '{count} open',
    title:    'Open work',
    approval: 'Approval: {operation}',
  },

  commands: {
    goAgent:         'Go to Agent',
    showPanel:       'Show agent panel',
    hidePanel:       'Hide agent panel',
    newConversation: 'New conversation',
    newSub:          'With the agent working in this vault',
    summarise:       'Summarise this vault’s research with the agent',
    summariseSub:    'Findings, coverage, open questions, next steps, with evidence',
    attachSelected:  'Attach {count} selected to conversation | Attach {count} selected to conversation',
    attachOpen:      'Attach what is open to conversation',
    pauseShare:      'Pause sharing this view with the agent',
    share:           'Share this view with the agent',
  },

  toasts: {
    connectFirst:   'Connect an agent first: Settings → Connections',
    filesLater:     'Attaching files arrives with Vault Files. Attach research objects from their menus for now.',
    cannotOpen:     '{what} cannot be opened from a conversation yet',
    couldNotSend:   'Could not send',
    couldNotLoad:   'Could not load agents',
    replyComplete:  'Reply complete: {text}',
    contextRefused: 'The context was refused',
  },
}

export type AgentPageMessages = typeof page

export default page
