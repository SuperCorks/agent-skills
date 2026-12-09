// Deterministic MCP transport used only by subprocess tests through --import.
const meeting = {
  id: 101, title: 'Pricing discussion', started_at: '2026-10-14 15:00 (UTC)', finished_at: '2026-10-14 15:30 (UTC)',
  duration_seconds: 1800, platform: 'GOOGLE_MEET', owner_name: 'Owner', participants: ['Owner', 'Jamie'],
};
const details = {
  metadata: meeting,
  minutes: [{ type: 'GENERIC', text: '<p><h2><b>Summary</b></h2></p><ul><li>Discussed pricing &amp; packaging.</li></ul>' }],
  tasks: [{ title: 'Prepare options', description: 'Two tiers.', timing: 'Friday', assigned_by: 'Owner', assigned_to: 'Jamie', task_type: 'TASK' }],
  decisions: [{ text: 'Keep two tiers.', details: '' }], issues: [], risks: [], requirements: [], highlights: [], noteworthy_details: [],
};

globalThis.fetch = async (url, request) => {
  if (url !== 'https://mcp.sembly.ai/mcp' || request.headers.Authorization !== 'Bearer fixture-token') {
    throw new Error('Unexpected MCP request.');
  }
  const message = JSON.parse(request.body);
  if (message.id === undefined) return new Response(null, { status: 202 });
  let result;
  if (message.method === 'initialize') {
    result = { protocolVersion: '2025-06-18', serverInfo: { name: 'Sembly MCP', version: 'fixture' }, capabilities: {} };
  } else if (message.method === 'tools/list') {
    result = { tools: [{ name: 'list_meetings' }, { name: 'get_meeting' }, { name: 'list_tasks' }] };
  } else {
    const { name } = message.params;
    const value = name === 'list_meetings' ? [meeting] : name === 'get_meeting' ? details
      : [{ ...details.tasks[0], meeting_id: 101, meeting_title: meeting.title, created_at: '2026-10-14 15:30 (UTC)' }];
    result = { content: [{ type: 'text', text: JSON.stringify(value) }], structuredContent: { result: value }, isError: false };
  }
  const body = `event: message\ndata: ${JSON.stringify({ jsonrpc: '2.0', id: message.id, result })}\n\n`;
  return new Response(body, { status: 200, headers: { 'content-type': 'text/event-stream' } });
};
