#!/usr/bin/env python3
from flask import Flask, request, jsonify, send_from_directory
import boto3
import requests
from urllib.parse import quote

app = Flask(__name__, static_folder='.')
ssm = boto3.client("ssm", region_name=boto3.Session().region_name)

def get_ssm_parameter(param_name):
    return ssm.get_parameter(Name=param_name, WithDecryption=True)["Parameter"]["Value"]

def get_cognito_token():
    client_id = get_ssm_parameter("/app/travelplanner/cognito_client_id")
    client_secret = get_ssm_parameter("/app/travelplanner/cognito_client_secret")
    token_url = get_ssm_parameter("/app/travelplanner/cognito_token_url")
    scope = get_ssm_parameter("/app/travelplanner/cognito_scope")
    
    response = requests.post(
        token_url,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": scope
        }
    )
    response.raise_for_status()
    return response.json()["access_token"]

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    prompt = data.get('prompt', '')
    session_id = data.get('session_id', '')
    
    try:
        bearer_token = get_cognito_token()
        agent_arn = get_ssm_parameter("/app/travelplanner/runtime_arn")
        region = boto3.Session().region_name
        
        encoded_arn = quote(agent_arn, safe="")
        endpoint_url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT"
        
        response = requests.post(
            endpoint_url,
            headers={
                "Authorization": f"Bearer {bearer_token}",
                "Content-Type": "application/json",
                "x-amzn-bedrock-agentcore-session-id": session_id
            },
            json={"prompt": prompt}
        )
        response.raise_for_status()
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
