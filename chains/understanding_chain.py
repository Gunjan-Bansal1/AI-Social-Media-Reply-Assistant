from langchain_core.prompts import PromptTemplate
from utils.llm_client import get_llm

def understand_tweet(message: str) -> str:
    llm = get_llm()

    prompt = PromptTemplate(
        input_variables=["message"],
        template=open("prompts/understand_tweet.txt", encoding="utf-8").read()
    )

    response = llm.invoke(prompt.format(message=message))
    return response.content.strip()
   