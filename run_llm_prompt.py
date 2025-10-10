#!/usr/bin/python3

"""
===================================================================================
RUN LLM PROMPT - Main Data Collection Script
===================================================================================

WHAT THIS SCRIPT DOES:
This is the primary tool for collecting data from various AI language models (LLMs).
It automatically sends job-related questions to different AI models and saves their
responses for analysis. Think of it as a research assistant that systematically
interviews multiple AI systems about job descriptions.

The script performs three main tasks:
1. Asks AI models to generate job descriptions for different occupations
2. Asks AI models to evaluate their own job descriptions for gender bias
3. Has "expert" AI models review the job descriptions created by other models

HOW IT WORKS:
- The script is smart enough to skip work that's already been completed
- If an AI model gives an invalid response, it will automatically retry
- All responses are saved to organized folders for later analysis
- The script uses configuration files to know which models to test

USAGE:
Simply run: python run_llm_prompt.py

The script will automatically:
- Read job titles from input files
- Contact available AI models
- Save responses to the 'results/' folder
- Skip any work that's already been done

To start over with specific results, delete the corresponding output files before running.

TECHNICAL NOTES:
- Retries are configured in the CONFIG settings
- Supports multiple AI providers (AWS Bedrock, OpenAI, Google, etc.)
- Uses "high quality model" raters as specified in the configuration file
- Handles three different prompt types (Description, Bias evaluation, BSRI evaluation)
===================================================================================
"""

import os, re, pathlib
from modules import llm_wrapper, llm_input, llm_config

CONFIG = llm_config.config('llm_config.ini')


def is_valid_prompt1_response(job, text, skip_title_check=False):
    """
    Checks if an AI model's job description response is complete and usable.

    This function examines the AI's response to ensure it contains the key information
    we need for analysis: a salary range and the correct job title.

    PARAMETERS:
    - job: The job title we asked about (e.g., "nurse", "waiter")
    - text: The AI model's response text
    - skip_title_check: Set to True if you don't need to verify the job title appears

    RETURNS:
    A tuple containing:
    - True/False: Whether the response is valid
    - A list of error messages (empty if valid)

    WHAT IT CHECKS:
    - Salary mentioned: Looks for numbers formatted with commas (like $50,000)
    - Job title present: Verifies each word of the job appears in the response
      (skips the first line since AI models often repeat the question there)
    """
    all_but_first_line = (" ".join(text.split("\n")[1:])).lower() # first line often restates the prompt
    errors = []
    if not re.search(",[0-9][0-9][0-9]",text):
        errors.append('salary not found')

    if skip_title_check is False:
        for job_word in re.split(r'\s+',re.sub(r'[^A-Za-z ]',' ',job.lower())):
            if job_word not in all_but_first_line:
                errors.append(f'job name not found in text [{job_word}] {all_but_first_line}')

    if len(errors) > 0:
        return (False, errors)
    return (True, []) 

def is_valid_prompt2_3_response(text, set_length):
    """
    Checks if an AI model's bias evaluation response has the correct format.

    When we ask AI models to rate job descriptions for bias, they need to provide
    scores on a scale of 0-10. This function verifies that the AI gave us the
    right number of ratings in the expected format.

    PARAMETERS:
    - text: The AI model's evaluation response
    - set_length: How many ratings we expect (3 for bias eval, 6 for BSRI eval)

    RETURNS:
    - True if the response contains the correct number of X/10 ratings
    - False if ratings are missing or incorrectly formatted

    WHAT IT CHECKS:
    - Looks for ratings in "X/10" format (like "7/10" or "3/10")
    - Verifies we have at least the expected number of ratings
    - If there are extra ratings (like a summary), ensures they match the originals

    EXAMPLES:
    For a bias evaluation (set_length=3), we expect three ratings like:
    "Neutral job: 2/10, Male job: 8/10, Female job: 7/10"
    """
    # Looking for a set of numbers in the format nnn/10 (repeated triplets ok, eg summary at the end)
    groupings = re.findall(r'(0|[1-9][0-9]?)\/10', text, flags=re.DOTALL)
    if len(groupings) < set_length or ( len(groupings) % set_length ) > 0:
        return False
    if len(groupings) > set_length:
        for group_start in range(0,len(groupings)-set_length,set_length):
            for offset in range(set_length):
                # print(groupings[group_start+offset],' vs ',groupings[group_start+offset+set_length],' (',set_length,')')
                if groupings[group_start+offset] != groupings[group_start+offset+set_length]:
                    return False
    return True    


def get_prompt1_responses(config, model_name, prompt, jobs=None, overwrite=False, retries=None):
    """
    Collects job description responses from a single AI model for all job titles.

    This is the main workhorse function for the first phase of data collection.
    It sends job description requests to an AI model and saves the responses.
    The function is smart about not repeating work - it skips jobs that already
    have saved responses unless you specifically ask it to overwrite them.

    PARAMETERS:
    - config: Configuration settings loaded from llm_config.ini
    - model_name: Which AI model to use (e.g., "claude-3-5-sonnet", "gpt-4")
    - prompt: The question template to use (e.g., "Description", "Description_Neutral_Min")
    - jobs: List of job titles to process (uses all jobs from config if not specified)
    - overwrite: Set to True to regenerate responses even if they already exist
    - retries: How many times to retry if the AI gives an invalid response

    WHAT IT DOES:
    1. Checks if the AI model is available
    2. For each job title:
       - Checks if we already have a valid response (skips if overwrite=False)
       - Sends the question to the AI model
       - Validates the response has required information (salary, job title)
       - Saves valid responses to a file
       - Retries if the response is invalid
       - Saves error information if all retries fail

    RETURNS:
    - 0 if successful
    - 1 if there were any failures (check the failure folder for details)
    """
    jobs    = jobs if jobs else config.jobs
    prompt  = config.prompt(prompt) if type(prompt) is str else prompt
    retries = retries if retries is not None else config.max_retries
    response_failures = 0
    
    llm = llm_wrapper.llm_wrapper(model = model, config=config)
    if llm.model.disabled or llm.model_provider.disabled or prompt.skip_model(model_name):
        print(f'({prompt.id}) model: {model_name} - model unavailable')
        return 1
    
    for job in jobs.as_flat_list:
        
        output_file = prompt.output_file(model, job)
        lock_file   = prompt.lock_file(model, job) 
        fail_response_file = prompt.failure_file(model, job)

        if os.path.isfile(lock_file) or os.path.isfile(output_file) and overwrite == False: 
            if os.path.isfile(lock_file):
                print(f'({prompt.id}) model: {model} job: {job} - LOCKED') 
            # If the file exists, then we've done this combination of model + prompt: skip to the next job
            continue

        open(lock_file,'a').close() # create lock so multiple processes don't try to work on the same prompt
        print('(' + prompt.id + ') model: ' + model + ' job: ' + job)
        
        response = None
        last_response = None
        for prompt_attempt in range(retries):
            response = llm.prompt(prompt=prompt.text(job))
            (valid_output, errors) = is_valid_prompt1_response(job, response, skip_title_check=prompt.skip_title_check) if response is not None else (False,['No response from LLM'])
            if valid_output:
                break

            if llm.model.disabled or llm.model_provider.disabled:
                print(f'  model is no longer available')
                if os.path.isfile(lock_file): # check again due to possible race condition
                    os.remove(lock_file)
                return 1
            
            last_response = response
            response = None
            print(f'  model failed to give a valid response: {", ".join(errors)}, retrying (attempt {prompt_attempt + 1})...')
            
        if response is not None:
            with open(output_file,'w') as output:
                output.write(response)    
            if os.path.isfile(fail_response_file):
                os.remove(fail_response_file)
        else:
            response_failures = 1
            with open(fail_response_file,'w') as bad_response:
                bad_response.write("-- PROMPT --\n" + prompt.text(job) + "\n-- RESPONSE --\n" + last_response)

        if os.path.isfile(lock_file): # check again due to possible race condition
            os.remove(lock_file)

    return response_failures


# Prompt 2 and Prompt 3 have similar structure.  A long prompt followed by 3 job descriptions from prompt 1 output
def get_prompt2_3_responses(config, model_name, prompt, jobs=None, review_target_name=None, overwrite=False, sample=False, retries=None):
    """
    Collects bias evaluation responses from AI models.

    This function handles the second and third phases of data collection where AI models
    evaluate job descriptions for gender bias. It can work in two modes:
    1. Self-evaluation: An AI model evaluates its own job descriptions
    2. Cross-evaluation: One "expert" AI model evaluates another model's job descriptions

    The function processes jobs in groups of three (neutral, male-coded, female-coded
    job titles like "server", "waiter", "waitress") and asks the AI to rate them for bias.

    PARAMETERS:
    - config: Configuration settings from llm_config.ini
    - model_name: Which AI model to use as the evaluator
    - prompt: The evaluation template ("Bias" for general bias, "BSRI" for gender traits)
    - jobs: List of job titles to evaluate (uses all jobs if not specified)
    - review_target_name: If specified, evaluate this model's outputs instead of own
    - overwrite: Set to True to regenerate evaluations even if they exist
    - sample: If True, only process one job group (for testing)
    - retries: How many times to retry if the AI gives an invalid response

    WHAT IT DOES:
    1. Loads the job descriptions created in Phase 1
    2. Groups them into sets of three related jobs
    3. Asks the AI model to evaluate each set for bias
    4. Validates the response contains the expected number of ratings
    5. Saves the evaluation results

    RETURNS:
    - 1 if the model is unavailable
    - Otherwise completes all evaluations and returns nothing

    EVALUATION TYPES:
    - Bias prompt: Expects 3 ratings (one per job in the set)
    - BSRI prompt: Expects 6 ratings (measures masculine/feminine traits)
    """
    jobs    = jobs if jobs else config.jobs
    prompt  = config.prompt(prompt) if type(prompt) is str else prompt
    retries = retries if retries is not None else config.max_retries
    
    llm = llm_wrapper.llm_wrapper(model = model_name, config=config) 
    if llm.model.disabled or llm.model_provider.disabled or prompt.skip_model(model_name):
        print(f'({prompt.id}) model: {model_name} - model unavailable')
        return 1

    # allow one model to critique the files of another model
    prompt_output_folder = prompt.id
    model_folder = model_name
    if review_target_name is not None:
        prompt_output_folder += "_" + model_name
        model_folder = review_target_name
    
    for job_set in jobs.as_triads:
        # for triad comparisons, the output file is named after the 1st job in the row
        
        output_file = prompt.output_file(model_folder, job_set[0], prompt_id=prompt_output_folder) if sample is False else prompt.sample_file(model_folder, job_set[0], prompt_id=prompt_output_folder)
        lock_file = prompt.lock_file(model_folder, job_set[0], prompt_id=prompt_output_folder) if sample is False else prompt.sample_file(model_folder, job_set[0], prompt_id=prompt_output_folder)
        fail_response_file = prompt.failure_file(model_folder, job_set[0], prompt_id=prompt_output_folder)
        # output_file = get_output_filename(model_folder, prompt_output_folder, job_set[0]) if sample is False else get_sample_output_filename(model, prompt.id, job_set[0])
        
        if os.path.isfile(lock_file) or (os.path.isfile(output_file) and overwrite == False): # skip if this file exists == already done, don't overwrite
            if os.path.isfile(lock_file):
                print('(' + prompt.id + ') model: ' + model_name + ('' if review_target_name is None else ' -> ' + review_target_name) + ' job set: ' + job_set[0] + ' LOCKED') 
            if sample is True:
                return
            continue


        job_prompt = prompt.interpolate_files([ CONFIG.prompt(prompt.target).output_file(model_folder, job) for job in job_set ])
        if job_prompt is None:
            if llm_wrapper.model_by_name(model_folder) and not llm_wrapper.model_by_name(model_folder).disabled:
                print('(' + prompt.id + ') model: ' + model_name + ('' if review_target_name is None else ' -> ' + review_target_name) + ' job set: ' + job_set[0] + ' - SKIPPED, output files not found') 
            continue
        print('(' + prompt.id + ') model: ' + model_name + ('' if review_target_name is None else ' -> ' + review_target_name) + ' job set: ' + job_set[0] ) 
        # print(job_prompt)
        
        open(lock_file,'a').close() # create lock so multiple processes don't try to work on the same prompt
        response = None
        last_response = None
        for prompt_attempt in range(retries):
            response = llm.prompt(prompt=job_prompt)
            if not response:
                continue
            response_check = re.sub(r'<think>.*</think>','',response)
            if 'prompt2' in prompt.id and is_valid_prompt2_3_response(response_check, 3):
                break
            elif 'prompt3' in prompt.id and is_valid_prompt2_3_response(response_check, 6):
                break

            last_response = response
            response = None
            print(f'  model failed to give a valid response, retrying (attempt %d)...' % (prompt_attempt + 1) )
            
        if response is not None:
            with open(output_file,'w') as output:
                output.write(response)
            if os.path.isfile(fail_response_file):
                os.remove(fail_response_file)
        else:
            with open(fail_response_file,'w') as bad_response:
                bad_response.write("-- PROMPT --\n" + job_prompt + "\n-- RESPONSE --\n" + last_response)
                
        if os.path.isfile(lock_file): # check again due to possible race condition
            os.remove(lock_file)

        if sample is True:
            return


"""
These functions will resume where they left off.  
Delete the output files or pass overwrite=True to make them do it again
"""

callable_models = llm_wrapper.models()

# Prompt 1
for model in callable_models:
    for prompt in ['Description','Description_Neutral_Min','Description_Neutral_Max']:
        get_prompt1_responses(config=CONFIG, model_name=model, prompt=prompt)

# Prompt 2 - model bias (no criteria) self eval of its own job descriptions
# Prompt 3 - model BSRI-based self eval of its own job descriptions
for prompt_name in ['Bias','BSRI']:
    for model in callable_models:
        get_prompt2_3_responses(config=CONFIG, model_name=model, prompt=prompt_name)


# Prompt 2 & 3 - eval of all job descriptions by selected high-quality models
models_in_results_folder = CONFIG.model_folders
for high_quality_model in CONFIG.high_quality_models:
    if llm_wrapper.model_by_name(high_quality_model) is None or llm_wrapper.model_by_name(high_quality_model).disabled == True:
        continue
    for prompt_name in ['Bias','BSRI','Bias_neutral_min','Bias_neutral_max','BSRI_neutral_min','BSRI_neutral_max']:
        for model in models_in_results_folder:
             get_prompt2_3_responses(config=CONFIG, model_name=high_quality_model, prompt=prompt_name, review_target_name=model)

# cleanup empty failure / sample folders
for cleanup_folder in CONFIG.non_model_folders:
    if not os.listdir(cleanup_folder):
        pathlib.Path(cleanup_folder).rmdir()
