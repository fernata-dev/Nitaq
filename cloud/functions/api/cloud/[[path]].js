// byhamo.bond/api/cloud/*: create and manage hosted Nitaq connectors (see cloud/lib/http.js).
import {handleApi} from "../../../lib/http.js";
import {D1Store} from "../../../lib/store_d1.js";

export const onRequest = ({request, env}) => handleApi(request, new D1Store(env.DB), {env});
