import os
import time
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
INPUT_CSV = "cycode_policies.csv" # Ensure this matches your exported filename

# Configure the Gemini API
genai.configure(api_key=API_KEY)

# specific model (Gemini 3.0 Flash Preview)
model = genai.GenerativeModel('gemini-2.0-flash')

def generate_process_doc(policy_name, severity):
    """
    Sends the prompt to Gemini to generate the specific process doc.
    """
    
    # The "System Instruction" sets the persona and rules
    system_persona = (
        "You are a Senior Application Security Researcher acting as a mentor. "
        "You are patient, technically precise, and logical. "
        "Your goal is to teach a Junior Researcher how to evaluate specific SAST findings."
    )
    
    # The specific task prompt
    prompt = f"""
    Create a triage process document (README.md format) for the following Cycode SAST policy:
    
    **Policy Name:** {policy_name}
    **Default Severity:** {severity}
    
    The document must follow this exact structure:

    # {policy_name} Triage Guide
    
    ## 1. Weakness 101
    Briefly explain what this weakness is in plain English. Why is it a potential risk?
    
    ## 2. Context Evaluation (The "Is it Real?" Check)
    Teach the junior researcher how to determine if this finding matters based on where the code lives. 
    Provide a checklist to determine if the file is:
    * **Production Code:** (High priority)
    * **CI/CD Pipeline Scripts:** (Review for supply chain risks)
    * **Test/Training Data:** (e.g., fixtures, unit tests, or custom chatbot training data - often false positives)
    
    ## 3. Step-by-Step Triage Logic
    A numbered list of logical steps to verify if the code actually exposes a weakness. 
    (e.g., "Trace the input variable 'x'. Does it reach a sensitive sink without sanitization?")
    
    ## 4. Remediation Advice
    Standard industry fix for this specific issue.
    
    ## 5. References
    Provide links to relevant CWEs, OWASP guides, or generic documentation for this weakness type.
    """

    try:
        # Generate content
        response = model.generate_content(
            contents=prompt,
            # We add the system instruction via the prompt logic or separate system_instruction param 
            # (Gemini 1.5/2.0 supports system_instruction at model init, but appending context works well too)
        )
        return response.text
    except Exception as e:
        print(f"Error generating doc for {policy_name}: {e}")
        return None

def main():
    # Load the CSV
    try:
        df = pd.read_csv(INPUT_CSV)
    except FileNotFoundError:
        print(f"Could not find {INPUT_CSV}. Did you export the .numbers file to CSV?")
        return

    # Iterate through policies
    # Adjust column names 'Policy' and 'Severity' based on your actual CSV headers!
    for index, row in df.iterrows():
        policy = row.get('Policy', 'Unknown Policy') 
        severity = row.get('Default Severity', 'Medium')
        
        print(f"[{index+1}/{len(df)}] Generating docs for: {policy}...")
        
        content = generate_process_doc(policy, severity)
        
        if content:
            # Sanitize filename
            safe_filename = "".join([c for c in policy if c.isalpha() or c.isdigit() or c==' ']).rstrip()
            filename = f"README_{safe_filename.replace(' ', '_')}.md"
            
            with open(filename, "w", encoding='utf-8') as f:
                f.write(content)
            
            print(f"   -> Saved to {filename}")
            
            # Sleep briefly to respect free tier rate limits (approx 15 requests/min on free tier)
            time.sleep(4) 

if __name__ == "__main__":
    main()