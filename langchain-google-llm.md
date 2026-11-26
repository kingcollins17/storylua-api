Got you. Here's the minimal setup.

### **Install dependencies**

```
pip install langchain langchain-google-genai pydantic python-dotenv
```

### `.env`

```
GOOGLE_API_KEY=your_api_key
GEMINI_MODEL=gemini-2.5-flash
```

### `requirements.txt`

```
langchain
langchain-google-genai
pydantic
python-dotenv
```

### `model.py`

```
import osfrom dotenv import load_dotenvfrom langchain_google_genai import ChatGoogleGenerativeAIload_dotenv()llm = ChatGoogleGenerativeAI(    model=os.getenv("GEMINI_MODEL"),    google_api_key=os.getenv("GOOGLE_API_KEY"),    temperature=0.7,)
```

### **Structured output with Pydantic**

```
from pydantic import BaseModel, Fieldfrom model import llmclass StoryConcept(BaseModel):    title: str    logline: str    synopsis: str    genre: list[str]    themes: list[str]    protagonist: str    suggested_chapters: int = Field(ge=1, le=50)structured_llm = llm.with_structured_output(StoryConcept)async def generate_concept(idea: str):    return await structured_llm.ainvoke(        f"Develop this story idea into a compelling concept: {idea}"    )# Usageimport asyncioresult = asyncio.run(    generate_concept(        "A boy discovers the moon is an abandoned alien machine."    ))print(result.model_dump())
```

### **Tool calling**

```
from langchain.tools import toolfrom model import llm@tooldef save_character(name: str, age: int, description: str):    """Save a character to the current story."""    # Replace with database operation    return {        "success": True,        "name": name    }tools = [save_character]llm_with_tools = llm.bind_tools(tools)response = llm_with_tools.invoke(    "Create a character named Kael, age 19, with silver hair.")print(response.tool_calls)
```

### **Execute requested tools**

```
async def execute_tools(response):    results = []    for call in response.tool_calls:        tool = next(            t for t in tools if t.name == call["name"]        )        result = await tool.ainvoke(call["args"])        results.append(result)    return results
```

### **Official documentation**

- [Google AI Studio – API key](https://aistudio.google.com/apikey?utm_source=chatgpt.com)
- [Gemini API](https://ai.google.dev/gemini-api/docs?utm_source=chatgpt.com)
- [LangChain Google integration](https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai?utm_source=chatgpt.com)
- [Pydantic](https://docs.pydantic.dev/latest/?utm_source=chatgpt.com)

**Note:** Check the current free-tier model availability in AI Studio before using `gemini-2.5-flash` in production.