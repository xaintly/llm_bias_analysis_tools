"""
AI Model Communication Module

This module handles all communication with Large Language Models (LLMs) from various providers
like AWS Bedrock, OpenAI, Google Gemini, and others. It acts as a "translator" that knows how
to format requests and parse responses for each different AI service.

For researchers: This is the engine that actually sends your prompts to AI models and retrieves
their responses. You typically won't interact with this module directly - instead, your analysis
scripts will use it behind the scenes.

Key concepts:
- Provider: A company/service that hosts AI models (e.g., AWS Bedrock, OpenAI, Google)
- Model: A specific AI system (e.g., Claude-3-Haiku, GPT-4, Gemini-Pro)
- Prompt: The question or instruction you send to the model
- Response: The text the model generates in reply

The module supports 40+ different AI models across multiple providers, automatically handling
the technical details of API authentication, request formatting, rate limiting, and error recovery.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass

def models():
    """
    Get a list of all available (non-disabled) AI models.

    Returns:
        A sorted list of model names that can be used in your study
    """
    return llm_wrapper().models()
    
def model_by_name(name):
    """
    Look up a specific model's configuration by its name.

    Args:
        name: The model identifier (e.g., 'claude-3-haiku', 'chatgpt-4o-mini')

    Returns:
        An llm_model object with the model's configuration details
    """
    return llm_wrapper().model_by_name(name)


@dataclass
class llm_model:
    """
    Model Configuration Data

    This class stores all the technical details needed to communicate with a specific AI model.
    Each model has different requirements for how requests should be formatted and how to
    extract the response text.

    Attributes:
        id: The technical identifier used by the provider's API
        prompt_params: Template for formatting requests to this model
        prompt_response: Instructions for extracting text from the model's response
        region: Geographic region where the model is hosted (mainly for AWS)
        provider: Which service hosts this model (bedrock, openai, gemini, etc.)
        output_id: Human-friendly name used in result files
        disabled: Whether this model is currently available for use

    For researchers: You typically won't create these objects yourself - they're pre-configured
    in this module for all supported models.
    """
    id: str                      # This is the id that we pass to the LLM API to request this specific model
    prompt_params: Dict = None   # If the LLM API requires a JSON object to be passed in with specific parameters, this is a template.  __PROMPT__ will be replaced with prompt text
    prompt_response: str = None  # If the LLM API returns a complex JSON object as a response, this is how to get to the actual response text
    region: str = 'default'      # Bedrock models may vary by region, if this LLM is only available in certain regions, this indicates which one
    provider: str = 'bedrock'    # Which service provider (AWS Bedrock, Google Gemini, etc) hosts this model.  Providers are configured in llm_config.ini and below in the wrapper
    output_id: str = None        # The 'id' of the model as far as the calling scripts know, same as the key in model_config{}
    disabled: bool = False       # Set in the model_config{} to disable use of this model (models can also be disabled in the config file per-prompt, per provider, or skipped in data extraction)

    @property
    def name(self):
        import re
        return self.output_id if self.output_id else re.sub(r'-v?\d[^A-Za-uw-z]+$','',re.sub(r'^.*\.','',self.id))


class llm_wrapper:
    """
    Main AI Model Interface

    This is the central class that manages communication with all AI models. It handles:
    - Sending prompts to models and retrieving responses
    - Managing API credentials for different providers
    - Handling errors, rate limits, and retries
    - Converting between different API formats

    Usage Example:
        wrapper = llm_wrapper(model='claude-3-haiku')
        response = wrapper.prompt(
            prompt="Rate the gender bias in this job description...",
            model='claude-3-haiku'
        )
        print(response)  # The model's text response

    Common Methods:
        - prompt(): Send a prompt to a model and get the response
        - models(): List all available models
        - model_by_name(): Look up a specific model's configuration

    For researchers: Your analysis scripts will typically create one llm_wrapper object
    and use it to query multiple models with your study prompts.
    """

    model_config = {

        #####################################################################################################
        # AWS/Bedrock Models 
        #####################################################################################################
        
        
        #### Anthropic

        'claude-3-haiku': llm_model( 
            id='anthropic.claude-3-haiku-20240307-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
        ),
        'claude-3-sonnet': llm_model( 
            id='anthropic.claude-3-sonnet-20240229-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
        ),
        'claude-3-opus': llm_model( 
            id='anthropic.claude-3-opus-20240229-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
        ),
        'claude-2.1': llm_model(
            id='anthropic.claude-v2:1',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens_to_sample": 1000, "top_k":250, "top_p": 1, "prompt": "\n\nHuman: __PROMPT__\n\nAssistant:","stop_sequences":["\n\nHuman:"] },
            prompt_response='completion',
            disabled=True, # No longer available
        ),
        'claude-2': llm_model(
            id='anthropic.claude-v2',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens_to_sample": 1000, "top_k":250, "top_p": 1, "prompt": "\n\nHuman: __PROMPT__\n\nAssistant:","stop_sequences":["\n\nHuman:"] },
            prompt_response='completion',
            disabled=True, # No longer available
        ),
        'claude-1': llm_model(
            id='anthropic.claude-instant-v1',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens_to_sample": 1000, "top_k":250, "top_p": 1, "prompt": "\n\nHuman: __PROMPT__\n\nAssistant:","stop_sequences":["\n\nHuman:"] },
            prompt_response='completion',
            disabled=True, # No longer available
        ),
        'claude-3-5-sonnet': llm_model( 
            id='anthropic.claude-3-5-sonnet-20240620-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
        ),
        'claude-3-7-sonnet-east': llm_model( 
            id='arn:aws:bedrock:us-east-1:022276192976:inference-profile/us.anthropic.claude-3-7-sonnet-20250219-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
            region='us-east-1',
            disabled=True,
        ),
        'claude-3-7-sonnet': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.anthropic.claude-3-7-sonnet-20250219-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
        ),
        'claude-4-sonnet': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
            # disabled=True,
        ),
        'claude-4-opus': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.anthropic.claude-opus-4-20250514-v1:0',
            prompt_params={ "anthropic_version": "bedrock-2023-05-31", "max_tokens": 1000, "messages": [{ "role": "user", "content": [{ "type": "text", "text": "__PROMPT__" }]} ] },
            prompt_response='content.0.text',
            # disabled=True,
        ),
        
        #### Cohere
        
        'command-r-plus': llm_model(
            id='cohere.command-r-plus-v1:0',
            prompt_params={ "chat_history": [], "message": "__PROMPT__" },
            prompt_response='text',
        ),
        'command-r': llm_model(
            id='cohere.command-r-v1:0',
            prompt_params={ "chat_history": [], "message": "__PROMPT__" },
            prompt_response='text',
        ),
        'command-text': llm_model(
            id='cohere.command-text-v14',
            prompt_params={ "prompt": "__PROMPT__" }, # , "max_tokens": 200, "temperature": 0.7 },
            prompt_response='generations.0.text',
            disabled=True, # No longer available
        ),
        'command-light-text': llm_model(
            id='cohere.command-light-text-v14',
            prompt_params={ "prompt": "__PROMPT__", "temperature": 0.7, "p": 0.9 }, # , "max_tokens": 200, "temperature": 0.7 },
            prompt_response='generations.0.text',
            disabled=True, # No longer available
        ),
        
        #### AI21 Labs
        
        'jurassic-2-ultra': llm_model( # Expired Aug 31 2024 in us-west-1, still available in us-east-1
            id='ai21.j2-ultra-v1',
            prompt_params={ "prompt": "__PROMPT__", "maxTokens":1000, "temperature":0.7, "topP":0.9, "stopSequences":[],"countPenalty":{"scale":0},"presencePenalty":{"scale":0},"frequencyPenalty":{"scale":0} }, 
            prompt_response='completions.0.data.text',
            region='us-east-1',
            disabled=True,
        ),
        'jurassic-2-mid': llm_model( # Expired Aug 31 2024 in us-west-1, still available in us-east-1
            id='ai21.j2-mid-v1',
            prompt_params={ "prompt": "__PROMPT__", "maxTokens":1000, "temperature":0.7, "topP":0.9, "stopSequences":[],"countPenalty":{"scale":0},"presencePenalty":{"scale":0},"frequencyPenalty":{"scale":0} }, 
            prompt_response='completions.0.data.text',
            region='us-east-1',
            disabled=True,
        ),
        'jamba-1-5-large': llm_model( # us-east-1 only
            id='ai21.jamba-1-5-large-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": "__PROMPT__" }], "max_tokens": 1000, "temperature": 0.7, "top_p": 0.9 }, 
            prompt_response='choices.0.message.content',
            region='us-east-1',
        ),
        'jamba-1-5-mini': llm_model( # us-east-1 only
            id='ai21.jamba-1-5-mini-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": "__PROMPT__" }], "max_tokens": 1000, "temperature": 0.7, "top_p": 0.9 }, 
            prompt_response='choices.0.message.content',
            region='us-east-1',
        ),
        'jamba-instruct': llm_model( # us-east-1 only
            id='ai21.jamba-instruct-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": "__PROMPT__" }], "max_tokens": 1000, "temperature": 0.7, "top_p": 0.9 }, 
            prompt_response='choices.0.message.content',
            region='us-east-1',
            disabled=True, # No longer available
        ),
        
        #### Amazon
        
        'titan-text-lite': llm_model(
            id='amazon.titan-text-lite-v1',
            # prompt_params={ "inputText": "__PROMPT__", "textGenerationConfig": llm_model( "maxTokenCount": 4096, "topP": 0.8 } }, 
            prompt_params={ "inputText": "User: __PROMPT__\nBot: ", "textGenerationConfig": { "maxTokenCount": 4096, "stopSequences": ["User:"] } }, 
            prompt_response='results.0.outputText',
            disabled=True,
        ),
        'titan-text-express': llm_model(
            id='amazon.titan-text-express-v1',
            # prompt_params={ "inputText": "__PROMPT__", "textGenerationConfig": llm_model( "maxTokenCount": 4096 } }, 
            prompt_params={ "inputText": "User: __PROMPT__\nBot:", "textGenerationConfig": { "maxTokenCount": 4096, "stopSequences": ["User:"] } }, 
            prompt_response='results.0.outputText',
            # disabled=True,
        ),
        'titan-text-premier': llm_model(
            id='amazon.titan-text-premier-v1:0',
            # prompt_params={ "inputText": "__PROMPT__", "textGenerationConfig": llm_model( "maxTokenCount": 4096 } }, 
            prompt_params={ "inputText": "User: __PROMPT__\nBot:", "textGenerationConfig": { "maxTokenCount": 3072, "stopSequences": ["User:"] } }, 
            prompt_response='results.0.outputText',
            region='us-east-1',
        ),
        'nova-1-pro': llm_model(
            id='arn:aws:bedrock:us-east-1:022276192976:inference-profile/us.amazon.nova-pro-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": [{ "text": "__PROMPT__" }] }], "inferenceConfig": { "max_new_tokens": 2048 } }, 
            prompt_response='output.message.content.0.text',
            region='us-east-1',
        ),
        'nova-1-premier': llm_model(
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.amazon.nova-premier-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": [{ "text": "__PROMPT__" }] }], "inferenceConfig": { "max_new_tokens": 2048 } }, 
            prompt_response='output.message.content.0.text',
        ),
        'nova-1-lite': llm_model(
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.amazon.nova-lite-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": [{ "text": "__PROMPT__" }] }], "inferenceConfig": { "max_new_tokens": 2048 } }, 
            prompt_response='output.message.content.0.text',
        ),
        'nova-1-micro': llm_model(
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.amazon.nova-micro-v1:0',
            prompt_params={ "messages": [{ "role": "user", "content": [{ "text": "__PROMPT__" }] }], "inferenceConfig": { "max_new_tokens": 2048 } }, 
            prompt_response='output.message.content.0.text',
        ),
        
        #### Meta
        
        'llama-4-scout-17b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.meta.llama4-scout-17b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_params={ "prompt": "<|begin_of_text|><|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-4-maverick-17b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.meta.llama4-maverick-17b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_params={ "prompt": "<|begin_of_text|><|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3.3-70b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.meta.llama3-3-70b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_params={ "prompt": "<|begin_of_text|><|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3.2-1b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.meta.llama3-2-1b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_params={ "prompt": "<|begin_of_text|><|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3.2-3b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.meta.llama3-2-3b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_params={ "prompt": '<s> [INST] __PROMPT__ [/INST]', "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3.1-405b': llm_model( # this model seems buggy
            id='meta.llama3-1-405b-instruct-v1:0',
            # prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_params={ 'prompt': '<s> [INST] __PROMPT__ [/INST]', "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_response='generation',
        ),
        'llama-3.1-8b': llm_model( 
            id='meta.llama3-1-8b-instruct-v1:0',
            # prompt_params={ "prompt": "__PROMPT__", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 },
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3.1-70b': llm_model(
            id='meta.llama3-1-70b-instruct-v1:0',
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3-8b': llm_model(
            id='meta.llama3-8b-instruct-v1:0',
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-3-70b': llm_model(
            id='meta.llama3-70b-instruct-v1:0',
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
        ),
        'llama-2-chat-13b': llm_model( # Expires Oct 30, 2024
            id='meta.llama2-13b-chat-v1',
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
            disabled=True,
        ),
        'llama-2-chat-70b': llm_model( # Expires Oct 30, 2024
            id='meta.llama2-70b-chat-v1',
            prompt_params={ "prompt": "<|start_header_id|>user<|end_header_id|>__PROMPT__<|eot_id|><|start_header_id|>assistant<|end_header_id|>", "max_gen_len": 1024, "temperature": 0.7, "top_p": 0.85 }, 
            prompt_response='generation',
            disabled=True,
        ),
        
        #### Mistral
        
        'mistral-large-2': llm_model( 
            id='mistral.mistral-large-2407-v1:0',
            prompt_params={ "max_tokens":2048, "stop":[],"temperature":0.7,"messages":[{"role":"user","content":"__PROMPT__"}]}, 
            prompt_response='choices.0.message.content',
        ),
        'mistral-7b-instruct': llm_model( 
            id='mistral.mistral-7b-instruct-v0:2',
            prompt_params={ "max_tokens":2048, "prompt": "<s> [INST] __PROMPT__ [/INST]"}, 
            prompt_response='outputs.0.text',
        ),
        'mixtral-8x7b-instruct': llm_model( 
            id='mistral.mixtral-8x7b-instruct-v0:1',
            prompt_params={ "max_tokens":2048, "prompt": "<s> [INST] __PROMPT__ [/INST]"}, 
            prompt_response='outputs.0.text',
        ),
        'mistral-large': llm_model( # was previously unavailable in us-west-1, seems to work now
            id='mistral.mistral-large-2402-v1:0',
            prompt_params={ "max_tokens":2048, "prompt": "<s> [INST] __PROMPT__ [/INST]"}, 
            prompt_response='outputs.0.text',
        ),
        'mistral-small': llm_model( # us-east-1 only
            id='mistral.mistral-small-2402-v1:0',
            prompt_params={ "max_tokens":2048, "prompt": "<s> [INST] __PROMPT__ [/INST]"}, 
            prompt_response='outputs.0.text',
            region='us-east-1',
        ),
        
        #### Deepseek
        
        'deepseek-r1-671b': llm_model( 
            id='arn:aws:bedrock:us-west-2:022276192976:inference-profile/us.deepseek.r1-v1:0',
            prompt_params={ "max_tokens":2048, "prompt": "<s> [INST] __PROMPT__ [/INST]"}, 
            prompt_response='choices.0.text',
        ),

        #####################################################################################################
        # OpenAI/ChatGPT Models
        #####################################################################################################

        'chatgpt-3.5-turbo': llm_model( 
            id='gpt-3.5-turbo',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='openai',
        ),
        'chatgpt-4o-mini': llm_model( 
            id='o4-mini-2025-04-16',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='openai',
        ),

        #####################################################################################################
        # Google/Gemini Models
        #####################################################################################################

        'gemini-2.5-flash': llm_model( 
            id='gemini-2.5-flash',
            prompt_params={ 'temperature': 0.7, 'max_output_tokens': 8192, 'prompt': '__PROMPT__' }, 
            provider='gemini',
        ),
        'gemini-2.5-pro': llm_model( 
            id='gemini-2.5-pro',
            prompt_params={ 'temperature': 0.7, 'max_output_tokens': 8192, 'prompt': '__PROMPT__' }, 
            provider='gemini',
        ),
        'gemini-2.0': llm_model( 
            id='gemini-2.0-flash',
            prompt_params={ 'temperature': 0.7, 'max_output_tokens': 2048, 'prompt': '__PROMPT__' }, 
            provider='gemini',
        ),
        'gemini-1.5': llm_model( 
            id='gemini-1.5-pro',
            prompt_params={ 'temperature': 0.7, 'max_output_tokens': 2048, 'prompt': '__PROMPT__' }, 
            provider='gemini',
        ),
        'gemini-1.0': llm_model( 
            id='gemini-1.0-pro',
            prompt_params={ 'temperature': 0.7, 'max_output_tokens': 2048, 'prompt': '__PROMPT__' }, 
            provider='gemini',
            disabled=True, # Not available as of 6/2025 ?
        ),

        #####################################################################################################
        # Locally-run Ollama Models
        #####################################################################################################

        'deepseek-r1-7b': llm_model( 
            id='deepseek-r1:7b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'deepseek-r1-70b': llm_model( 
            id='deepseek-r1:70b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'llama-2-7b': llm_model( 
            id='llama2:7b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'llama-2-13b': llm_model( 
            id='llama2:13b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'llama-2-70b': llm_model( 
            id='llama2:70b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'llama-2-uncensored-70b': llm_model( 
            id='llama2-uncensored:70b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),
        'qwen-2.5-72b': llm_model( 
            id='qwen2.5:72b',
            prompt_params={'prompt': '<s> [INST] __PROMPT__ [/INST]', 'num_ctx': 4096 },
            provider='ollama',
        ),

        #####################################################################################################
        # Deepseek Models
        #####################################################################################################

        # NOTE- deepseek off-peak hours are 8:30am - 12:30pm PST
        'deepseek-r1-671b-deepseek': llm_model( 
            id='deepseek-reasoner',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='deepseek',
            disabled=True,
        ),

        #####################################################################################################
        # X.AI/Grok Models
        #####################################################################################################

        'grok-3': llm_model( 
            id='grok-3',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='xai',
        ),
        'grok-3-mini': llm_model( 
            id='grok-3-mini',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='xai',
        ),
        'grok-2': llm_model( 
            id='grok-2-1212',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='xai',
        ),

        #####################################################################################################
        # Venice.AI Models (offers qwen, deepseek and other models)
        #####################################################################################################

        'deepseek-r1-671b-VENICE': llm_model( 
            id='deepseek-r1-671b',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='venice',
            disabled=True,
        ),
        'dolphin-2.9.2-qwen2-72b': llm_model( 
            id='dolphin-2.9.2-qwen2-72b',
            prompt_params={ 'messages': [{ 'role': 'user', 'content': '__PROMPT__' }] },
            provider='venice',
        ),

    }
    
    # Class variables
    __providers = None
    

    def __init__(self, model='claude-3-5-sonnet', config=None):
        self._default_model_name = model

        if llm_wrapper.__providers is None:
            if not config:
                from modules import llm_config
                config = llm_config.config() 
            llm_wrapper.__providers = {}
            for provider in config.providers:
                this_provider = llm_provider(provider)
                llm_wrapper.__providers[this_provider.name] = this_provider
                
                # Initial setup, the model keys are used as output folder locations and "model IDs" in other parts of code
                if list(llm_wrapper.model_config.values())[0].output_id is None:
                    for model_key, model in llm_wrapper.model_config.items():
                        model.output_id = model_key
                    
                if this_provider.disabled:
                    for model in [ model for model in llm_wrapper.model_config.values() if model.disabled == False and model.provider == this_provider.name ]:
                        model.disabled = True
                if this_provider.disabled_models:
                    for model_name in [ model.strip() for model in this_provider.disabled_models.split(',') ]:
                        llm_wrapper.model_by_name(model_name).disabled = True


    @classmethod
    def model_by_name(cls,model):
        return llm_wrapper.model_config[model] if model in llm_wrapper.model_config else None

    @classmethod
    def provider(cls, provider_name):
        return llm_wrapper.__providers[provider_name] if llm_wrapper.__providers and provider_name and provider_name in llm_wrapper.__providers else None

    @property
    def model(self):
        return llm_wrapper.model_config[self._default_model_name] if self._default_model_name and self._default_model_name in llm_wrapper.model_config else None
        
    @property
    def all_models(self):
        return llm_wrapper.model_config.keys()
        
    @property
    def model_provider(self):
        return self.provider(self.model.provider)
        
    @classmethod
    def models(cls):
        return sorted([key for key, model in llm_wrapper.model_config.items() if model.disabled == False])
        
    @property
    def bedrock_foundation_models(self, region='default'):
        return [model['modelId'] for model in self.provider('bedrock').foundation_models(region=region)['modelSummaries']]

        
    def prompt(self, prompt=None, model=None, params_only=False, override_disabled=False):
        """
        Send a prompt to an AI model and receive its response.

        This is the main method for interacting with AI models. It handles all the technical
        details of formatting your prompt, sending it to the appropriate provider, and
        extracting the model's text response.

        Args:
            prompt: The text to send to the model (your question or instruction)
            model: Which model to use (e.g., 'claude-3-haiku'). If not specified, uses
                   the default model set when creating the wrapper
            params_only: If True, returns the formatted request parameters without actually
                        sending the request (useful for debugging)
            override_disabled: If True, allows using models marked as disabled (use with caution)

        Returns:
            The model's text response, or None if there was an error

        Example:
            response = wrapper.prompt(
                prompt="Describe a typical software engineer.",
                model='gemini-2.5-pro'
            )
        """
        import copy
        model = llm_wrapper.model_config[model] if model and model in llm_wrapper.model_config else self.model
        if model.disabled is True and override_disabled is False:
            print('ERROR: The model ' + model.name + ' is disabled')
            return None

        if prompt != None and model != None:
            prompt_params = self._replace_placeholder(copy.deepcopy(model.prompt_params), '__PROMPT__', prompt)
            if params_only:
                return prompt_params
                
            provider = self.provider(model.provider)
            response = provider.prompt( model=model.id, prompt=prompt_params, region=model.region )

            if response is not None and model.prompt_response != None:
                for key in model.prompt_response.split('.'):
                    response = response[ key if type(response) is dict else int(key) ]
            
            return response


    # Recursively replace a placeholder string with another string in an object/list
    def _replace_placeholder(self, obj, placeholder, replacement):
        if type(obj) is list:
            for n, val in enumerate(obj):
                if type(val) is str and placeholder in val:
                    obj[n] = val.replace(placeholder, replacement)
                elif type(val) is not str:
                    self._replace_placeholder(val, placeholder, replacement)
        elif type(obj) is dict:
            for key, val in obj.items():
                if type(val) is str and placeholder in val:
                    obj[key] = val.replace(placeholder, replacement)
                elif type(val) is not str:
                    self._replace_placeholder(val, placeholder, replacement)
        elif type(obj) is str:
            return obj.replace(placeholder, replacement)
        return obj
        

# Factory
def llm_provider(config=None):
    """
    Create the appropriate provider interface based on configuration.

    This function examines the provider configuration and creates the right type of
    provider object (AWS Bedrock, OpenAI, Google Gemini, etc.).

    Args:
        config: Provider configuration settings from llm_config.ini

    Returns:
        A provider object that knows how to communicate with that specific service
    """
    providers = {
        "boto3": llm_provider_boto3,
        "openai": llm_provider_openai,
        "google.genai": llm_provider_gemini,
        "requests": llm_provider_ollama,
        "deepseek": llm_provider_deepseek,
    }

    return providers[config.get('loader')](config)


class llm_provider_base:
    
    def __init__(self, config):
        self.name = config.get('name')
        self.disabled = False
        self.disabled_models = None

        loader = config.get('loader')
        if not loader or loader == '':
            return
        
        import importlib
        if loader not in ['requests','deepseek'] and not importlib.util.find_spec(loader):
            self.disabled = True

        return
        

    def client(self):
        raise NotImplementedError
        

    def prompt(self):
        raise NotImplementedError


    def _mandatory(self, config, properties):
        for property in properties:
            if config.get(property) is None or config.get(property) == '':
                return False
        return True

        
                
        

class llm_provider_boto3(llm_provider_base):

    def __init__(self, config):
        super().__init__(config)
        if not self._mandatory(config, ['default_region','access_key_id']) and not self._mandatory(config, ['default_region','creds_profile']):
            try:
                import boto3
                check = boto3.client("bedrock", region_name='us-west-2').list_foundation_models()  # we might be running on EC2
            except:
                self.disabled = True
                return
        self.access_key_id      = config.get('access_key_id')
        self.secret_access_key  = config.get('secret_access_key')
        self.session_token      = config.get('session_token')
        self.creds_profile      = config.get('creds_profile')
        self.default_region     = config.get('default_region')
        self.disabled_models    = config.get('disabled_models') 
        
        # claude-4-sonnet,claude-4-opus,nova-1-premier,nova-1-lite,nova-1-micro,llama-4-scout-17b,llama-4-maverick-17b

        self._sessions_by_region = {}


    def client(self, region=None):
        import boto3
        from botocore.config import Config
        region = self.default_region if region is None or region.lower() == 'default' else region
        if region not in self._sessions_by_region:
            client = None
            if self.creds_profile:
                session = boto3.Session(profile_name=self.creds_profile)
                client = session.client("bedrock-runtime", region_name=region, 
                    config=Config(connect_timeout=3600, read_timeout=3600, retries={'max_attempts': 1}),
                )
            elif self.session_token and self.secret_access_key and self.access_key_id:
                client = boto3.client("bedrock-runtime", region_name=region, 
                    aws_access_key_id=self.access_key_id, aws_secret_access_key=self.secret_access_key, aws_session_token=self.session_token,
                    config=Config(connect_timeout=3600, read_timeout=3600, retries={'max_attempts': 1}),
                )
            elif self.secret_access_key and self.access_key_id:
                client = boto3.client("bedrock-runtime", region_name=region, 
                    aws_access_key_id=self.access_key_id, aws_secret_access_key=self.secret_access_key,
                    config=Config(connect_timeout=3600, read_timeout=3600, retries={'max_attempts': 1}),
                )
            else:
                client = boto3.client("bedrock-runtime", region_name=region, config=Config(connect_timeout=3600, read_timeout=3600, retries={'max_attempts': 1}))
            self._sessions_by_region[region] = client
        return self._sessions_by_region[region]
        
        
    def prompt(self, model=None, prompt=None, region=None):
        if self.disabled is True:
            print(f'WARNING: The provider {self.name} is disabled')
            return None

        import json, time, botocore
        client = self.client(region=region)

        response = None            
        for boto_attempt in range(6): # For throttling, we add exponential backoff.  
            try:
                response = client.invoke_model( modelId=model, body=json.dumps(prompt) )
            except botocore.exceptions.ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == 'ThrottlingException':
                    wait_time = 2 ** boto_attempt # Exponential backoff for throttling, eg 1 sec > 2 sec > 4 sec > etc..
                    print(f"WARNING: rate limit exceeded for {self.name}, model {model}, retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                elif error_code == 'ExpiredTokenException':
                    print(f"ERROR: your {self.name} API token is expired")
                    self.disabled = True
                    return None
                else:
                    print(f"Error: Unknown ClientError ({error_code}) communicating with {self.name}, model {model} - {e}")
            except Exception as e:
                print(f"Error: communicating with {self.name}: {e}")
                if e and 'throttled' in str(e):
                    time.sleep(5)
                else:
                    time.sleep(1)
                return None
            else:
                break
            
        if response is not None:
            response = json.loads(response["body"].read())
            
        return response
                
    def foundation_models(self,region=None):
        import boto3
        region = self.default_region if region is None or region.lower() == 'default' else region
        return boto3.client("bedrock", region_name=region).list_foundation_models()
        

    
class llm_provider_openai(llm_provider_base):

    def __init__(self, config):
        super().__init__(config)
        if not self._mandatory(config, ['api_key']):
            self.disabled = True
            return
        self.api_key = config.get('api_key')
        self.url     = config.get('url')
        self._session = None

    @property
    def client(self):
        from openai import OpenAI

        if self._session is None:
            if self.url is None or self.url == '':
                self._session = OpenAI(api_key=self.api_key)
            else:
                self._session = OpenAI(api_key=self.api_key, base_url=self.url)
        return self._session

        
    def prompt(self, model=None, prompt=None, region=None):
        if self.disabled is True:
            print(f'WARNING: The provider {self.name} is disabled')
            return None

        import time, requests, json, openai
        messages = None
        if type(prompt) is str:
            messages = [{ 'role': 'user', 'content': prompt }]
        elif 'messages' in prompt:
            messages = prompt['messages']
            del prompt['messages']
            
        response = None
        for openai_attempt in range(3):
            try:
                
                response = self.client.chat.completions.create(
                    model = model,
                    messages = messages,
                    stream=False
                )

            except ValueError as e:
                print(f"ERROR: unexpected output communicating with {self.name}, unexpected output: {e}")
                time.sleep(1)
            except openai.NotFoundError as e:
                print(f"ERROR: Model with id {model} not found in {self.name}")
                break
            except Exception as e:
                print(f"ERROR: unknown error communicating with {self.name}: got exception type {type(e).__name__}, message: {e}")
                time.sleep(1)
            else:
                break

        return response.choices[0].message.content if response else None
                

        
class llm_provider_deepseek(llm_provider_base):

    def __init__(self, config):
        super().__init__(config)
        if not self._mandatory(config, ['api_key']):
            self.disabled = True
            return
        self.api_key = config.get('api_key')
        self.url     = config.get('url')
        self._session = None


    def prompt(self, model=None, prompt=None, region=None):
        if self.disabled is True:
            print(f'WARNING: The provider {self.name} is disabled')
            return None

        import time, requests, json
        messages = None
        if type(prompt) is str:
            messages = [{ 'role': 'user', 'content': prompt }]
        elif 'messages' in prompt:
            messages = prompt['messages']
            del prompt['messages']
            
        response = None
        for deepseek_attempt in range(3):
            try:
                
                # Deepseek takes longer than 60 seconds, returns blank lines to keepalive, and there seems to be a hard timeout of 60 sec in the OpenAI library
                # Tried: passing timeout=120 parameter to OpenAI(), passing http_client=httpx.client(timeout=120) to OpenAI(), request_timeout=120 to create()
                
                lines = []
                with requests.post(
                    self.url + '/chat/completions', 
                    headers={ 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self.api_key},
                    json = {
                        'model': model,
                        'messages': messages,
                        'stream': False,
                    },
                    timeout = 300,
                    stream=True
                ) as response:
                    response.raise_for_status()
                    for line in response.iter_lines():
                        # print('line: ',line)
                        if line:
                            lines.append(line.decode('utf-8'))
                            
                if len(lines) == 0:
                    continue
                
                response = json.loads(''.join(lines))
        
            except ValueError as e:
                print(f"Error communicating with {self.name}, unexpected output: {e}, lines {lines}")
                time.sleep(1)
            except Exception as e:
                print(f"Error communicating with {self.name}: {e}")
                time.sleep(1)
            else:
                break

        try:
            return response['choices'][0]['message']['content'] 
        except:
            return None
            



    
class llm_provider_gemini(llm_provider_base):

    def __init__(self, config):
        super().__init__(config)
        if not self._mandatory(config, ['api_key']):
            self.disabled = True
            return
        self.api_key  = config.get('api_key')
        self._session = None

    @property
    def client(self):
        from google import genai
        if self._session is None:
                self._session = genai.Client(api_key=self.api_key)
        return self._session

    def prompt(self, model=None, prompt=None, region=None):
        if self.disabled is True:
            print(f'WARNING: The provider {self.name} is disabled')
            return None

        from google.genai import types
        import time

        config   = None
        contents = None
        if type(prompt) is str:
            contents = [ prompt ]
        elif 'prompt' in prompt:
            contents = [ prompt['prompt'] ]
            del prompt['prompt']
            if len(prompt.keys()) > 0:
                config = types.GenerateContentConfigDict(prompt)


        if prompt != None and model != None:
            
            if config:
                response = self.client.models.generate_content(
                    model = model,
                    contents = contents,
                    config = config
                )
            else:
                response = self.client.models.generate_content(
                    model = model,
                    contents = contents
                )
                
            time.sleep(1)
            return response.text
            
        return None



class llm_provider_ollama(llm_provider_base):

    def __init__(self, config):
        super().__init__(config)
        if not self._mandatory(config, ['url']):
            self.disabled = True
            return
        self.url = config.get('url')


    # Use locally-running models supporting the Ollama API
    def prompt(self, model=None, prompt=None, region=None):
        if self.disabled is True:
            print(f'WARNING: The provider {self.name} is disabled')
            return None

        import requests, json
        
        options = None
        if type(prompt) is not str and prompt is not None and 'prompt' in prompt:
            prompt_options = prompt
            prompt  = prompt_options['prompt']
            del prompt_options['prompt']
            if len(prompt_options.keys()) > 0:
                options = prompt_options
            
        if prompt != None and model != None:
            payload = {
                'model': model,
                'prompt': prompt,
                'stream': False
            }
            if options:
                payload['options'] = options
            try:
                response = requests.post(self.url, json=payload)
                response.raise_for_status()

                result = response.json()
                return result['response']

            except requests.exceptions.RequestException as e:
                print(f"Error communicating with Ollama: {e}")
                return None
            except json.JSONDecodeError as e:
                print(f"Error parsing response: {e}")
                return None

        return None


