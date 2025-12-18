import requests

def llm(query):
    url = "https://api-inference.huggingface.co/models/meta-llama/Meta-Llama-3-8B-Instruct"
    token = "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"  # Replace with your Hugging Face token
    parameters = {
        "max_new_tokens": 5000,
        "temperature": 0.01,
        "top_k": 50,
        "top_p": 0.95,
        "return_full_text": False
    }
  
    prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>You are a helpful and smart assistant. You accurately provide answer to the provided user query.<|eot_id|><|start_header_id|>user<|end_header_id|> Here is the query: ```{query}```.
    Provide precise and concise answer.<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""
  
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
  
    prompt = prompt.replace("{query}", query)
  
    payload = {
        "inputs": prompt,
        "parameters": parameters
    }
  
    response = requests.post(url, headers=headers, json=payload)

    # Check if the response was successful
    if response.status_code != 200:
        print(f"Error: {response.status_code} - {response.text}")
        return None

    try:
        # Extract the generated text
        response_data = response.json()
        print(f"Response JSON: {response_data}")  # Debugging line
        response_text = response_data[0]['generated_text'].strip()
        return response_text
    except (KeyError, IndexError, TypeError) as e:
        print(f"Error processing response: {e}")
        print(f"Full response: {response.json()}")
        return None

# Test the function
result = llm('write a python program to generate fibonacci series')
if result:
    print(result)
else:
    print("No valid response received from the LLM.")
