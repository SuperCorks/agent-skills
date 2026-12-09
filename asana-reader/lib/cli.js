/**
 * CLI utilities for Asana Reader skill
 */

/**
 * Parse command-line arguments
 * @param {string[]} [argv=process.argv.slice(2)]
 * @returns {Object<string, string | boolean>}
 */
function parseArgs(argv = process.argv.slice(2)) {
  const args = {};
  
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    
    if (arg.startsWith('--')) {
      const withoutDashes = arg.slice(2);
      
      // Handle --flag=value
      if (withoutDashes.includes('=')) {
        const [key, ...valueParts] = withoutDashes.split('=');
        args[toCamelCase(key)] = valueParts.join('=');
      }
      // Handle --flag value or --flag (boolean)
      else {
        const key = toCamelCase(withoutDashes);
        const nextArg = argv[i + 1];
        
        if (nextArg && !nextArg.startsWith('--')) {
          args[key] = nextArg;
          i++; // Skip next arg since we consumed it
        } else {
          args[key] = true;
        }
      }
    }
  }
  
  return args;
}

/**
 * Convert kebab-case to camelCase
 * @param {string} str
 * @returns {string}
 */
function toCamelCase(str) {
  return str.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
}

/**
 * Print help text and exit
 * @param {string} helpText
 */
function printHelp(helpText) {
  console.log(helpText);
  process.exit(0);
}

/**
 * Output JSON data to stdout
 * @param {any} data
 */
function outputJson(data) {
  console.log(JSON.stringify(data, null, 2));
}

/**
 * Output error to stderr and exit
 * @param {Error} error
 */
function outputError(error) {
  const errorOutput = {
    error: error.toJSON ? error.toJSON() : {
      code: 'UNKNOWN_ERROR',
      message: error.message,
      remediation: 'Check the error details and try again',
    },
  };
  
  console.error(JSON.stringify(errorOutput, null, 2));
  process.exit(1);
}

/**
 * Check that year, month and day name a real calendar date (no rollover)
 * @param {string} y
 * @param {string} m
 * @param {string} d
 * @returns {boolean}
 */
function isCalendarDate(y, m, d) {
  const date = new Date(Date.UTC(Number(y), Number(m) - 1, Number(d)));
  return date.getUTCFullYear() === Number(y)
    && date.getUTCMonth() === Number(m) - 1
    && date.getUTCDate() === Number(d);
}

const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/;
const DATE_TIME = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(?:[zZ]|[+-](\d{2}):?(\d{2}))$/;

/**
 * Parse a --since value: an ISO date-time with an offset, or a YYYY-MM-DD date (read as UTC midnight)
 * @param {string | boolean | undefined} value
 * @returns {string | null} ISO 8601 string, or null when invalid
 */
function parseSince(value) {
  if (typeof value !== 'string' || !value.trim()) return null;
  const text = value.trim();
  const dateOnly = DATE_ONLY.exec(text);
  if (dateOnly) {
    const [, y, m, d] = dateOnly;
    if (!isCalendarDate(y, m, d)) return null;
    return new Date(Date.UTC(Number(y), Number(m) - 1, Number(d))).toISOString();
  }
  const dateTime = DATE_TIME.exec(text);
  if (!dateTime) return null;
  const [, y, m, d, hh, mm, ss = '00', oh = '00', om = '00'] = dateTime;
  if (!isCalendarDate(y, m, d)) return null;
  if (Number(hh) > 23 || Number(mm) > 59 || Number(ss) > 59) return null;
  if (Number(oh) > 23 || Number(om) > 59) return null;
  const time = Date.parse(text);
  return Number.isNaN(time) ? null : new Date(time).toISOString();
}

module.exports = {
  parseSince,
  parseArgs,
  printHelp,
  outputJson,
  outputError,
};
