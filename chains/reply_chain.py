from langchain_core.prompts import PromptTemplate
from utils.llm_client import get_llm
from chains.language_chain import detect_language
import os

def generate_reply(comment_text: str, detected_language: str, detected_intent: str = "general") -> str:
    # Use a slightly higher temperature for variety but keep it low for brand safety
    # Fixed at 0.4 as per user request to reduce hallucination
    llm = get_llm()
    llm.temperature = 0.4

    template_path = os.path.join("prompts", "generate_reply.txt")
    template = open(template_path, encoding="utf-8").read()
    
    prompt = PromptTemplate(
        input_variables=["comment_text", "detected_language"],
        template=template
    )

    # 1. Initial Generation
    formatted_prompt = prompt.format(comment_text=comment_text, detected_language=detected_language)
    response = llm.invoke(formatted_prompt)
    reply = response.content.strip()

    # 2. Validation Loop (Hard Enforcement)
    # Skip validation for very short emoji responses
    if len(reply) > 4:
        # A. Language Check
        actual_lang = detect_language(reply)
        lang_mismatch = actual_lang.lower() != detected_language.lower() and detected_language.lower() != "mixed"
        
        # B. Intent Correlation Check (Anti-Hallucination)
        # If intent is Query but reply is just "Thank you/Gratitude", it's likely a hallucination
        intent_hallucination = False
        if detected_intent.lower() == "query":
            gratitude_keywords = ["thank you", "thanks", "glad you", "शुक्रिया", "धन्यवाद"]
            is_pure_gratitude = any(keyword in reply.lower() for keyword in gratitude_keywords) and "?" not in reply
            if is_pure_gratitude:
                intent_hallucination = True
                print(f"[REPLY_CHAIN] Intent mismatch: Comment is Query, but reply is pure gratitude.")

        # Trigger Regeneration if either failed
        if lang_mismatch or intent_hallucination:
            error_reason = f"wrong language ({actual_lang})" if lang_mismatch else "missing answer to user query (it was pure gratitude)"
            print(f"[REPLY_CHAIN] Triggering regeneration due to: {error_reason}")
            
            retry_message = (
                f"STRICT INSTRUCTION: The previous reply was invalid because of: {error_reason}. "
                f"You MUST rewrite the reply for the comment '{comment_text}' strictly in {detected_language}. "
                f"If the intent is 'Query', you MUST answer the question or ask for clarification. Do NOT just say 'Thank you'."
            )
            
            retry_response = llm.invoke(retry_message)
            reply = retry_response.content.strip()

    return reply
