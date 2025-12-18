import shlex
import requests
from django.shortcuts import render
from django.views import View
from urllib.parse import urlparse
from jira import JIRA
from generator.utils import is_running_in_docker
import os
from openai import OpenAI


class GenerateCodeView(View):
    template_api = "generator/generate_code.html"
    template_jira = "generator/jira_testcases.html"

    def get(self, request):
        context = {
            "mode": "api",  # default tab
            "curl_command": "",
            "test_case_types": [],
            "generated_code": "",
            "generated_assertions": "",
            "plain_english_testcases": "",
            "fetched_openapi_json": "",
            "error_message": "",
            "story_id": "",
            "positive_cases": "",
            "negative_cases": "",
            "edge_cases": "",
        }
        return render(request, self.template_api, context)

    def post(self, request):
        mode = request.POST.get("mode", "api")
        context = {
            "mode": mode,
            "curl_command": request.POST.get("curl_command", ""),
            "test_case_types": request.POST.getlist("test_case_type"),
            "generated_code": "",
            "generated_assertions": "",
            "plain_english_testcases": "",
            "fetched_openapi_json": "",
            "error_message": "",
            "story_id": request.POST.get("story_id", ""),
            "positive_cases": "",
            "negative_cases": "",
            "edge_cases": "",
        }
        if mode == "api":
            user_input = request.POST.get("curl_command", "").strip()
            test_case_types = request.POST.getlist("test_case_type")
            generated_code = ""
            generated_assertions = ""
            plain_english_testcases = ""
            parsed_headers = ""
            parsed_body = ""
            parsed_auth = ""
            error_message = ""
            fetched_openapi_json = None

            def get_testcase_context(types):
                if not types:
                    return "Generate a mix of positive, negative, and edge case test scenarios."
                prompts = []
                if "positive" in types:
                    prompts.append("positive test cases that validate correct and expected API behavior")
                if "negative" in types:
                    prompts.append("negative test cases that check for invalid input, error handling, and failure scenarios")
                if "edge" in types:
                    prompts.append("edge case test cases that cover boundary values and unusual situations")
                return "Generate " + ", ".join(prompts) + "."

            testcase_context = get_testcase_context(test_case_types)

            if user_input:
                if self.is_swagger_url(user_input):
                    try:
                        openapi_json = self.fetch_openapi_json(user_input)
                        fetched_openapi_json = openapi_json
                        # For demo: pick the first path/endpoint
                        endpoint, method, example_response = self.extract_first_endpoint_and_example(openapi_json)
                        if example_response:
                            generated_assertions = self.generate_assertions_with_llm(example_response)
                            generated_code = f"// Endpoint: {endpoint} ({method.upper()})\n// Example response used for assertions above."
                            # Generate plain English test cases
                            plain_english_testcases = self.generate_plain_english_testcases(example_response, testcase_context)
                        else:
                            error_message = "No example response found in Swagger/OpenAPI spec."
                    except Exception as e:
                        error_message = f"Error processing Swagger URL: {e}"
                else:
                    # Parse the cURL command (existing flow)
                    parsed_curl = self.parse_curl_command(user_input)
                    if parsed_curl:
                        parsed_headers = parsed_curl.get("headers", {})
                        parsed_body = parsed_curl.get("body", {})
                        parsed_auth = parsed_headers.get("Authorization", "")
                        response_body = self.execute_curl(parsed_curl)
                        if response_body and not isinstance(response_body, dict):
                            error_message = f"API Response Error: {response_body}"
                        elif response_body:
                            generated_code = self.generate_test_method(parsed_curl, "")
                            generated_assertions = self.generate_assertions_with_llm(response_body)
                            plain_english_testcases = self.generate_plain_english_testcases(response_body, testcase_context)
                        else:
                            error_message = "Error executing API call."
                    else:
                        error_message = "Invalid cURL command provided."
            else:
                error_message = "Please provide a cURL command or Swagger URL."

            context.update({
                "curl_command": user_input,
                "generated_code": generated_code,
                "generated_assertions": generated_assertions,
                "plain_english_testcases": plain_english_testcases,
                "parsed_headers": parsed_headers,
                "parsed_body": parsed_body,
                "parsed_auth": parsed_auth,
                "error_message": error_message,
                "fetched_openapi_json": fetched_openapi_json,
                "test_case_types": test_case_types,
            })
            return render(request, self.template_api, context)
        elif mode == "jira":
            story_id = request.POST.get("story_id", "").strip()
            test_case_types = request.POST.getlist("test_case_type")
            positive_cases = ""
            negative_cases = ""
            edge_cases = ""
            error_message = ""

            if not story_id:
                error_message = "Please provide a JIRA story ID."
            elif not test_case_types:
                error_message = "Please select at least one test case type."
            else:
                try:
                    # JIRA Cloud credentials (set these securely in environment variables or Django settings)
                    JIRA_SERVER = "https://chirumamillabhargav.atlassian.net/"
                    JIRA_EMAIL = ""
                    JIRA_API_TOKEN = ""

                    jira = JIRA(
                        server=JIRA_SERVER,
                        basic_auth=(JIRA_EMAIL, JIRA_API_TOKEN)
                    )
                    issue = jira.issue(story_id)
                    story_text = f"{issue.fields.summary}\n\n{issue.fields.description}"

                    if "positive" in test_case_types:
                        positive_cases = self.generate_cases_with_llm(story_text, "positive")
                    if "negative" in test_case_types:
                        negative_cases = self.generate_cases_with_llm(story_text, "negative")
                    if "edge" in test_case_types:
                        edge_cases = self.generate_cases_with_llm(story_text, "edge")
                except Exception as e:
                    error_message = f"Error: {str(e)}"

            context.update({
                "story_id": story_id,
                "test_case_types": test_case_types,
                "positive_cases": positive_cases,
                "negative_cases": negative_cases,
                "edge_cases": edge_cases,
                "error_message": error_message,
            })
            return render(request, self.template_jira, context)
        else:
            return render(request, self.template_api, context)

    def parse_curl_command(self, curl_command):
        """
        Parses a cURL command to extract the HTTP method, URL, headers, and body.
        """
        import shlex
        from urllib.parse import urlparse

        try:
            tokens = shlex.split(curl_command)
            method = "GET"
            url = ""
            headers = {}
            body = None

            ignore_flags = {"--location", "-L", "--silent", "--compressed", "--insecure"}

            i = 0
            while i < len(tokens):
                token = tokens[i]

                if token == "curl":
                    i += 1
                    while i < len(tokens) and tokens[i].startswith("--"):
                        i += 1
                    url = tokens[i]

                elif token in ("-X", "--request"):
                    method = tokens[i + 1].upper()
                    i += 1

                elif token in ("-H", "--header"):
                    header = tokens[i + 1]
                    key, value = header.split(":", 1)
                    headers[key.strip()] = value.strip()
                    i += 1

                elif token in ("-d", "--data", "--data-raw", "--data-binary"):
                    body = tokens[i + 1]
                    i += 1

                elif token in ignore_flags:
                    i += 1
                    continue

                elif token.startswith("--"):
                    i += 1
                    continue

                i += 1

            parsed_url = urlparse(url)
            if not parsed_url.scheme or not parsed_url.netloc:
                raise ValueError(f"Invalid URL: {url}")

            if body and body.strip().startswith("{") and body.strip().endswith("}"):
                import json
                try:
                    body = json.loads(body)
                except json.JSONDecodeError as e:
                    print(f"Error decoding JSON body: {e}")

            return {
                "method": method,
                "url": url,
                "headers": headers,
                "body": body,
            }

        except Exception as e:
            print(f"Error parsing cURL command: {e}")
            return None

    def execute_curl(self, parsed_curl):
        """Executes the API call using the parsed cURL command."""
        try:
            method = parsed_curl["method"]
            url = parsed_curl["url"]
            headers = parsed_curl["headers"]
            body = parsed_curl["body"]

            # Debug log
            print(f"Executing API call: Method={method}, URL={url}, Headers={headers}, Body={body}")

            response = None

            if method == "GET":
                response = requests.get(url, headers=headers, params=body)
            elif method == "POST":
                if "application/json" in headers.get("Content-Type", ""):
                    response = requests.post(url, headers=headers, json=body)
                else:
                    response = requests.post(url, headers=headers, data=body)
            elif method == "PUT":
                response = requests.put(url, headers=headers, data=body)
            elif method == "PATCH":
                response = requests.patch(url, headers=headers, data=body)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers)

            # Log response
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Content: {response.text}")

            if response.status_code in [200, 201]:
                content_type = response.headers.get("Content-Type", "")
                if content_type.startswith("application/json"):
                    return response.json()  # Parse JSON response
                else:
                    print(f"Non-JSON Response: {response.text}")
                    return {"error": "Non-JSON response", "content": response.text}
            else:
                raise ValueError(f"API call failed with status code {response.status_code} and response: {response.text}")

        except Exception as e:
            print(f"Error executing API call: {e}")
            return {"error": str(e)}

    def generate_test_method(self, parsed_curl, assertions):
        """Generates a REST Assured test method."""
        method_name = f"test{parsed_curl['url'].split('/')[-1].split('?')[0].replace('-', '').capitalize()}"

        base_url = parsed_curl["url"].split("?")[0]
        headers = parsed_curl.get("headers", {})
        body = parsed_curl.get("body", "")

        headers_code = (
            ".headers({})".format(", ".join([f'"{k}", "{v}"' for k, v in headers.items()]))
            if headers
            else ""
        )
        body_code = f'.body("{body}")' if body else ""

        test_method_template = f"""
        @Test(testName = "AutoGenerated Test", groups = {{TestGroup.REGRESSION, TestGroup.SP_API}}, description = "Auto-generated test method")
        public void {method_name}() {{
            CustomSoftAssert cs = new CustomSoftAssert();
            HashMap<Object, Object> body = new HashMap<>();
            {body_code}

            Response apiResponse = ApiResponse.postApiResponse(
                "{base_url}",
                Constants.SpapiConstants.SPAPI_GET_DETAILS_SECURE,
                new HashMap<>(),
                body,
                new HashMap<>(),
                null
            );

            {assertions}
            cs.assertAll();
        }}
        """
        return test_method_template.strip()

    def generate_assertions_with_llm(self, response_body):
        """Generates assertions using the LLM API."""
        url = "https://api-inference.huggingface.co/models/meta-llama/Meta-Llama-3-8B-Instruct"
        token = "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"

        prompt = f"""
        Generate TestNG assertions for the following JSON response:
        {response_body}
        Each assertion should follow this format:
        cs.assertEquals(ApiUtils.getJsonPath(response, "json.path"), "expected_value", "Verifying key: 'key_name'");
        Generate assertions for all keys in the JSON response, including nested keys. Do not skip any key and Do not include the $ symbol in JSON paths
        """

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 1000,
                "temperature": 0.3,
                "top_k": 50,
                "top_p": 0.95,
            }
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()

            if isinstance(response_data, list) and len(response_data) > 0:
                raw_output = response_data[0].get("generated_text", "").strip()
                assertions = [
                    line.strip()
                    for line in raw_output.splitlines()
                    if line.strip().startswith("cs.assertEquals")
                ]
                return "\n".join(assertions) if assertions else "Error: No valid assertions generated."
            else:
                return "Error: Failed to generate assertions from LLM."
        except Exception as e:
            return f"Error: {str(e)}"

    def is_swagger_url(self, input_str):
        # Accept any valid HTTP(S) URL as a potential OpenAPI/Swagger endpoint
        return input_str.startswith("http://") or input_str.startswith("https://")

    def fetch_openapi_json(self, swagger_url):
        # Enhanced: Robustly fetch OpenAPI JSON from any URL, even with non-standard content-type or internal SSL
        import requests
        from requests.exceptions import SSLError, ConnectionError, RequestException
        headers = {
            "Accept": "application/json, text/plain, */*"
        }
        if "/swagger-ui/" in swagger_url:
            base = swagger_url.split("/swagger-ui/")[0]
            openapi_url = base + "/v3/api-docs"
        else:
            openapi_url = swagger_url
        try:
            resp = requests.get(openapi_url, timeout=10, headers=headers)
            resp.raise_for_status()
            try:
                return resp.json()
            except Exception:
                # Try to parse as JSON even if content-type is wrong
                import json
                return json.loads(resp.text)
        except SSLError:
            # Try again with verify=False for self-signed/internal certs
            try:
                resp = requests.get(openapi_url, timeout=10, verify=False, headers=headers)
                resp.raise_for_status()
                try:
                    result = resp.json()
                except Exception:
                    import json
                    result = json.loads(resp.text)
                result['__ssl_warning__'] = 'Warning: SSL verification was skipped. This may be insecure.'
                return result
            except Exception as e:
                raise Exception(f"SSL certificate error and retry with verify=False failed: {e}")
        except ConnectionError as conn_err:
            raise Exception(f"Connection error while fetching OpenAPI JSON: {conn_err}. The URL may be internal, down, or not accessible from this environment.")
        except RequestException as req_err:
            raise Exception(f"Request error while fetching OpenAPI JSON: {req_err}")
        except Exception as e:
            raise Exception(f"Unexpected error while fetching OpenAPI JSON: {e}")

    def extract_first_endpoint_and_example(self, openapi_json):
        # Find the first endpoint with a response example or generate from schema
        paths = openapi_json.get("paths", {})
        components = openapi_json.get("components", {})
        schemas = components.get("schemas", {})
        for endpoint, methods in paths.items():
            for method, details in methods.items():
                responses = details.get("responses", {})
                for code, resp in responses.items():
                    content = resp.get("content", {})
                    for mediatype, mediadetail in content.items():
                        example = mediadetail.get("example")
                        if not example:
                            # Try 'examples' dict
                            examples = mediadetail.get("examples", {})
                            if examples:
                                example = list(examples.values())[0].get("value")
                        if not example:
                            # Try to generate from schema
                            schema = mediadetail.get("schema")
                            if schema:
                                example = self._generate_example_from_schema(schema, schemas)
                        if example:
                            return endpoint, method, example
        return None, None, None

    def _generate_example_from_schema(self, schema, all_schemas=None):
        # Recursively generate a sample JSON from a schema
        if all_schemas is None:
            all_schemas = {}
        if "$ref" in schema:
            ref = schema["$ref"]
            ref_name = ref.split("/")[-1]
            if ref_name in all_schemas:
                return self._generate_example_from_schema(all_schemas[ref_name], all_schemas)
            else:
                return {}
        t = schema.get("type")
        if t == "object":
            props = schema.get("properties", {})
            return {k: self._generate_example_from_schema(v, all_schemas) for k, v in props.items()}
        elif t == "array":
            items = schema.get("items", {})
            return [self._generate_example_from_schema(items, all_schemas)]
        elif t == "string":
            return "string"
        elif t == "integer":
            return 0
        elif t == "number":
            return 0.0
        elif t == "boolean":
            return True
        else:
            return "example"

    def generate_plain_english_testcases(self, response_body, testcase_context):
        """Generate plain English test cases using LLM and the selected context."""
        url = "https://api-inference.huggingface.co/models/meta-llama/Meta-Llama-3-8B-Instruct"
        token = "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"
        prompt = f"""
        {testcase_context}\nGiven the following JSON response:\n{response_body}\nWrite the test cases in plain English, one per line.
        """
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 1000,
                "temperature": 0.3,
                "top_k": 50,
                "top_p": 0.95,
            }
        }
        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()
            if isinstance(response_data, list) and len(response_data) > 0:
                raw_output = response_data[0].get("generated_text", "").strip()
                return raw_output
            else:
                return "Error: Failed to generate plain English test cases from LLM."
        except Exception as e:
            return f"Error: {str(e)}"

    def generate_cases_with_llm(self, story_text, case_type):
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        prompt = f"""
You are a senior QA engineer. Given the following JIRA story:\n{story_text}\n
        Write detailed {case_type} test cases in plain English, one per line. Ensure you cover all relevant validations, including the following:
        Functional behavior as described in the story
        Boundary and edge cases (e.g., minimum, maximum, empty inputs)
        Input validations (mandatory fields, data types, formats)
        UI correctness (labels, messages, layout)
        Appropriate error and success messages
        Usability and user flow logic

        Make sure no validation or critical scenario related to the story is missed.
"""

      
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a senior QA engineer"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                timeout=30
                )

            return response.choices[0].message.content.strip()
        
        except Exception as e:
            return f"Error: {str(e)}"
        

        
        