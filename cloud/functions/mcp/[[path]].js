// byhamo.bond/mcp/<secret>: the hosted Nitaq MCP server (see cloud/lib/http.js).
import {handleMcp} from "../../lib/http.js";
import {D1Store} from "../../lib/store_d1.js";

export const onRequest = ({request, env}) => handleMcp(request, new D1Store(env.DB), {env});
