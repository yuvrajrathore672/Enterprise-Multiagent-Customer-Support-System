from app.config import setting
from langchain_core.messages import SystemMessage , HumanMessage
from langchain_groq import ChatGroq
from functools import lru_cache

@lru_cache(maxsize=1)
def chat_model():
    return ChatGroq(model=setting.groq_chat_model,
                    temperature=0)

def respond(system,question):
    output = chat_model().invoke([SystemMessage(content=system),HumanMessage(content=question)]).content

    if isinstance(output,str):
        return output

    if isinstance(output,list):
        return " ".join(x.get("text", "") for x in output if isinstance(x, dict)).strip()

    return str(output)
