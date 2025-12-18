from django import forms

class CodeGeneratorForm(forms.Form):
    curl_input = forms.CharField(
        label="cURL Command",
        required=False,
        widget=forms.Textarea(attrs={"placeholder": "Paste your cURL command here"})
    )
    base_url = forms.URLField(label="Base URL", required=False)
    api_endpoint = forms.CharField(label="API Endpoint", required=False)
    http_method = forms.ChoiceField(
        choices=[("GET", "GET"), ("POST", "POST"), ("PUT", "PUT"), ("DELETE", "DELETE")],
        required=False
    )
    headers = forms.CharField(label="Headers (JSON)", required=False, widget=forms.Textarea)
    query_params = forms.CharField(label="Query Parameters (JSON)", required=False, widget=forms.Textarea)
    request_body = forms.CharField(label="Request Body (JSON)", required=False, widget=forms.Textarea)
    response_body = forms.CharField(label="Response Body (JSON)", required=False, widget=forms.Textarea)
