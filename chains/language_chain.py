from langchain_core.prompts import PromptTemplate
from utils.llm_client import get_llm

def detect_language(tweet_text: str) -> str:
    llm = get_llm()

    prompt = PromptTemplate(
        input_variables=["message"],
        template=open("prompts/language_detect.txt").read()
    )

    response = llm.invoke(prompt.format(message=tweet_text))
    return response.content.strip()
