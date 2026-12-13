// The query selects the original module outside the exact import map entry.
// Keep every upstream key, including alternative login and recovery methods.
import original from './langSign-CKsmcCo6.js?original';

const copy = JSON.parse(document.getElementById('login-copy').textContent);
export default { ...original, ...copy };
