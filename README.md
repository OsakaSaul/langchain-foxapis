# langchain-foxapis

FoxAPIs as [LangChain](https://python.langchain.com) tools: enrich a person, find a work email, search the United Kingdom company register. Each call goes to `https://api.foxapis.com` with your key and spends credits from the same balance as the REST API and MCP; the live price of every call is on https://foxapis.com/pricing?ref=gh-langchain. No results, no charge.

```bash
pip install langchain-foxapis
```

```python
from langchain_foxapis import FoxAPIsToolkit

tools = FoxAPIsToolkit(api_key="...").get_tools()   # or set FOXAPIS_API_KEY
# hand `tools` to any LangChain agent, or call one directly:
tools[1].invoke({"website": "example.com", "name": "Ada Lovelace"})
```

Get a key with free starting credits: https://foxapis.com/trial?ref=gh-langchain. The key is read from `FOXAPIS_API_KEY` when you do not pass one.

Tools: `foxapis_enrich_person`, `foxapis_find_email`, `foxapis_uk_company_search`. More calls are in the [FoxAPIs MCP server](https://foxapis.com/mcp/) and the [REST API](https://foxapis.com/docs/?ref=gh-langchain).

Tested with `python test_foxapis.py` against a local fake server using the real `langchain-core` (no key, no credits). Not tested against the live API in this package's own tests. Python 3.9 or newer, standard library plus `langchain-core`.

MIT license.

---

Part of the Fox family, made by one developer: [FoxAPIs](https://foxapis.com), [FoxPlug](https://foxplug.com), [GetFoxChat](https://getfoxchat.com) and [MentionFox](https://mentionfox.com). Every product is listed at https://github.com/OsakaSaul/OsakaSaul .
