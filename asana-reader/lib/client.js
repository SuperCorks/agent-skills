/**
 * Asana API wrapper using asana SDK v3.x
 */

const { SkillError } = require('./errors');

/**
 * Create Asana API instances configured with a token
 * 
 * @param {typeof import('asana')} asana - Asana SDK module
 * @param {string} token - Personal Access Token
 * @returns {Object} Object with API instances
 */
function createClient(asana, token) {
  // Configure the global API client with the token
  const apiClient = asana.ApiClient.instance;
  apiClient.authentications['token'].accessToken = token;
  
  // Return API instances
  return {
    tasks: new asana.TasksApi(),
    stories: new asana.StoriesApi(),
    typeahead: new asana.TypeaheadApi(),
    workspaces: new asana.WorkspacesApi(),
    projects: new asana.ProjectsApi(),
  };
}

/**
 * Handle Asana API errors and convert to SkillError
 * 
 * @param {Error} err - Error from Asana API
 * @throws {SkillError}
 */
function handleAsanaError(err, notFoundCode = 'ASANA_TASK_NOT_FOUND') {
  const status = err.status || err.statusCode;
  const errorMessage = err.value?.errors?.[0]?.message || err.message;

  switch (status) {
    case 401:
      throw new SkillError('ASANA_AUTH_INVALID', errorMessage);
    
    case 403:
      throw new SkillError(notFoundCode, 'Permission denied');
    
    case 404:
      throw new SkillError(notFoundCode, errorMessage);
    
    case 429:
      throw new SkillError('ASANA_RATE_LIMITED');
    
    default:
      throw new SkillError('ASANA_API_ERROR', errorMessage);
  }
}

// Fields to request for task details
const TASK_OPT_FIELDS = [
  'name',
  'notes',
  'completed',
  'completed_at',
  'due_on',
  'due_at',
  'start_on',
  'start_at',
  'assignee',
  'assignee.name',
  'projects',
  'projects.name',
  'tags',
  'tags.name',
  'parent',
  'parent.name',
  'num_subtasks',
  'created_at',
  'modified_at',
  'permalink_url',
  'custom_fields',
  'custom_fields.name',
  'custom_fields.display_value',
  'custom_fields.type',
].join(',');

/**
 * Get a task by GID with full details
 * 
 * @param {Object} client - Client from createClient
 * @param {string} taskGid - Task GID
 * @returns {Promise<Object>} Task object
 * @throws {SkillError}
 */
async function getTask(client, taskGid) {
  try {
    const result = await client.tasks.getTask(taskGid, {
      opt_fields: TASK_OPT_FIELDS,
    });
    return result.data;
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err);
  }
}

/**
 * Retry one Asana request when it hits the rate limit (HTTP 429).
 * Waits for the provider's Retry-After header when present, else 60 seconds.
 *
 * @param {() => Promise<any>} call - Makes the request; called again on each retry
 * @param {Object} [options]
 * @param {number} [options.tries=3] - Total attempts
 * @param {(ms: number) => Promise<void>} [options.sleep] - Wait function (tests)
 * @returns {Promise<any>}
 */
async function withRateLimitRetry(call, options = {}) {
  const tries = options.tries ?? 3;
  const sleep = options.sleep ?? (ms => new Promise(resolve => setTimeout(resolve, ms)));
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await call();
    } catch (err) {
      const status = err.status || err.statusCode;
      if (status !== 429 || attempt >= tries) throw err;
      const header = err.response?.headers?.['retry-after'];
      const seconds = Number.parseInt(header, 10);
      await sleep((Number.isFinite(seconds) && seconds > 0 ? seconds : 60) * 1000);
    }
  }
}

/**
 * Follow an SDK collection's pages. Each page request is retried on its own
 * when rate limited, so a retry resumes from the same cursor.
 *
 * @param {Object} firstPage - First page returned by the SDK (has data and nextPage())
 * @param {number} maxPages - Stop after this many pages
 * @param {Object} [retryOptions] - Passed to withRateLimitRetry
 * @returns {Promise<{items: Object[], truncated: boolean}>}
 */
async function collectPages(firstPage, maxPages, retryOptions) {
  const items = [];
  let page = firstPage;
  let pages = 0;
  while (page && Array.isArray(page.data) && page.data.length > 0) {
    items.push(...page.data);
    pages += 1;
    const nextPage = page._response ? page._response.next_page : page.next_page;
    if (!nextPage || typeof page.nextPage !== 'function') {
      return { items, truncated: false };
    }
    if (pages >= maxPages) {
      return { items, truncated: true };
    }
    const current = page;
    page = await withRateLimitRetry(() => current.nextPage(), retryOptions);
  }
  return { items, truncated: false };
}

/**
 * Get comments (stories) for a task, following pagination
 *
 * @param {Object} client - Client from createClient
 * @param {string} taskGid - Task GID
 * @param {Object} [options]
 * @param {number} [options.maxPages=20] - Stop after this many pages of 100 stories
 * @returns {Promise<{comments: Object[], truncated: boolean}>}
 * @throws {SkillError}
 */
async function getTaskCommentPages(client, taskGid, options = {}) {
  const maxPages = options.maxPages ?? 20;
  try {
    const first = await withRateLimitRetry(() => client.stories.getStoriesForTask(taskGid, {
      limit: 100,
      opt_fields: 'text,created_at,created_by,created_by.name,type,resource_subtype',
    }));
    const { items, truncated } = await collectPages(first, maxPages);
    const comments = items.filter(s => s.type === 'comment' || s.resource_subtype === 'comment_added');
    return { comments, truncated };
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err);
  }
}

/**
 * Get comments (stories) for a task
 * 
 * @param {Object} client - Client from createClient
 * @param {string} taskGid - Task GID
 * @returns {Promise<Object[]>} Array of comment story objects
 * @throws {SkillError}
 */
async function getTaskComments(client, taskGid) {
  const { comments } = await getTaskCommentPages(client, taskGid);
  return comments;
}

/**
 * Search for tasks using typeahead API
 * 
 * @param {Object} client - Client from createClient
 * @param {string} workspaceGid - Workspace GID 
 * @param {string} query - Search query
 * @returns {Promise<Object[]>} Array of matching tasks
 * @throws {SkillError}
 */
async function searchTasks(client, workspaceGid, query) {
  try {
    const result = await client.typeahead.typeaheadForWorkspace(workspaceGid, {
      resource_type: 'task',
      query,
      opt_fields: 'name,completed',
    });

    return result.data || [];
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err);
  }
}

/**
 * Get workspaces for the authenticated user
 * 
 * @param {Object} client - Client from createClient
 * @returns {Promise<Object[]>} Array of workspace objects
 * @throws {SkillError}
 */
async function getWorkspaces(client) {
  try {
    const result = await client.workspaces.getWorkspaces({
      opt_fields: 'name,is_organization',
    });

    return result.data || [];
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err);
  }
}

/**
 * Get projects for a workspace
 * 
 * @param {Object} client - Client from createClient
 * @param {string} workspaceGid - Workspace GID
 * @param {Object} options - Optional filters
 * @param {boolean} options.archived - Include archived projects (default: false)
 * @returns {Promise<Object[]>} Array of project objects
 * @throws {SkillError}
 */
async function getProjects(client, workspaceGid, options = {}) {
  try {
    const result = await client.projects.getProjectsForWorkspace(workspaceGid, {
      opt_fields: 'name,archived,color,created_at,modified_at,owner,owner.name,notes,permalink_url',
      archived: options.archived || false,
    });

    return result.data || [];
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err);
  }
}

/**
 * List a project's tasks modified since a time, following pagination
 *
 * @param {Object} client - Client from createClient
 * @param {string} projectGid - Project GID
 * @param {string} sinceIso - ISO 8601 date-time
 * @param {Object} [options]
 * @param {number} [options.maxPages=10] - Stop after this many pages of 100
 * @returns {Promise<{tasks: Object[], truncated: boolean}>}
 * @throws {SkillError}
 */
async function getTasksModifiedSince(client, projectGid, sinceIso, options = {}) {
  const maxPages = options.maxPages ?? 10;
  try {
    const first = await withRateLimitRetry(() => client.tasks.getTasks({
      project: projectGid,
      modified_since: sinceIso,
      limit: 100,
      opt_fields: TASK_OPT_FIELDS,
    }));
    const { items, truncated } = await collectPages(first, maxPages);
    return { tasks: items, truncated };
  } catch (err) {
    if (err instanceof SkillError) throw err;
    handleAsanaError(err, 'ASANA_PROJECT_NOT_FOUND');
  }
}

module.exports = {
  collectPages,
  createClient,
  withRateLimitRetry,
  getTasksModifiedSince,
  getTask,
  getTaskCommentPages,
  getTaskComments,
  searchTasks,
  getWorkspaces,
  getProjects,
  TASK_OPT_FIELDS,
};
