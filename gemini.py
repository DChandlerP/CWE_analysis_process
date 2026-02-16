import os
import time
import pandas as pd
from google import genai
from google.genai import types
from google.api_core import exceptions
from dotenv import load_dotenv
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
    retry_if_exception_type,
    before_sleep_log
)
import logging

# --- CONFIGURATION ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
INPUT_CSV = "cycode_policies.csv"

# Configure logging to see retry attempts
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize the client (New SDK structure for Gemini 3)
try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    logger.error(f"Error initializing Gemini client: {e}")
    client = None

@retry(
    retry=retry_if_exception_type(
        (exceptions.ResourceExhausted, exceptions.ServiceUnavailable)
    ),
    wait=wait_random_exponential(multiplier=1, max=60),
    stop=stop_after_attempt(15),
    before_sleep=before_sleep_log(logger, logging.INFO)
)
def generate_process_doc_with_backoff(policy_name, severity):
    """
    Sends the prompt to Gemini 3 Pro with retry logic for rate limits.
    """
    if not client:
        return None
    
    system_persona = (
        "You are a Senior Application Security Researcher acting as a mentor. "
        "You are patient, technically precise, and logical. "
        "Your goal is to teach a Junior Researcher how to evaluate specific SAST findings."
    )
    
    prompt = f"""
    Create a triage process document (README.md format) for the following Cycode SAST policy:
    
    **Policy Name:** {policy_name}
    **Default Severity:** {severity}
    
    The document must follow this exact structure:

    # {policy_name} Triage Guide
    
    ## 1. Weakness 101
    Briefly explain what this weakness is in plain English. Why is it dangerous?
    
    ## 2. Context Evaluation (The "Is it Real?" Check)
    Teach the junior researcher how to determine if this finding matters based on where the code lives. 
    Provide a checklist to determine if the file is:
    * **Production Code:** (High priority - Focus here)
    * **CI/CD Pipeline Scripts:** (Low Priority - Ignore)
    * **Test/Training Data:** (False Positive - Ignore)
    
    ## 3. Step-by-Step Triage Logic
    A numbered list of logical steps to verify if the code is actually vulnerable. 
    (e.g., "Trace the input variable 'x'. Does it reach a sensitive sink without sanitization?")
    
    ## 4. Remediation Advice
    Standard industry fix for this specific issue.
    
    ## 5. References
    Provide links to relevant CWEs, OWASP guides, or generic documentation for this vulnerability type.
    """

    # Gemini 3 Pro Configuration
    response = client.models.generate_content(
        model="gemini-3-pro-preview", # or 'gemini-3-pro' if available in your region
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_persona,
            thinking_config=types.ThinkingConfig(
                include_thoughts=False, # Set to True if you want to see the "reasoning" in the logs
            ), 
        )
    )
    
    # Extract text content manually to avoid "thought_signature" warnings
    final_text = ""
    if response.candidates and response.candidates[0].content and response.candidates[0].content.parts:
        for part in response.candidates[0].content.parts:
            if part.text:
                final_text += part.text
            
    return final_text

def main():
    # Load the CSV
    try:
        df = pd.read_csv(INPUT_CSV)
    except FileNotFoundError:
        print(f"Could not find {INPUT_CSV}. Did you export the .numbers file to CSV?")
        return

    # Iterate through policies
    # Adjust column names 'Policy' and 'Severity' based on your actual CSV headers!
    total_policies = len(df)
    for index, row in df.iterrows():
        policy = row.get('Policy', 'Unknown Policy') 
        severity = row.get('Default Severity', 'Medium')
        
        print(f"[{index+1}/{total_policies}] Generating docs for: {policy}...")
        
        try:
            content = generate_process_doc_with_backoff(policy, severity)
            
            if content:
                # Sanitize filename
                safe_filename = "".join([c for c in policy if c.isalpha() or c.isdigit() or c==' ']).rstrip()
                filename = f"{safe_filename.replace(' ', '_')}.md"
                
                with open(filename, "w", encoding='utf-8') as f:
                    f.write(content)
                
                print(f"   -> Saved to {filename}")
                
                # Sleep between successful requests to be polite to the API
                # 30 seconds is a safe default for free tier (approx 2 RPM)
                print("   Waiting 30 seconds to respect rate limits...")
                time.sleep(30) 
                
        except Exception as e:
            print(f"Failed to generate doc for {policy} after retries: {e}")

if __name__ == "__main__":
    main()