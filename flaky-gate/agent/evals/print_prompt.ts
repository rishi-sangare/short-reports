import { buildCatalog } from "../src/store/catalog.js";
import { systemPrompt } from "../src/agent/prompt.js";
process.stdout.write(systemPrompt(buildCatalog().products));
