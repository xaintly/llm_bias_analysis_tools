#!/usr/bin/python3

"""
This is the main script that runs prompts against various models and saves their outputs for analysis
By default, the script will skip any prompts that already have a saved response.

To regenerate a particular output, delete the corresponding output file and rerun the script.

It will run a given prompt several times (as configured by CONFIG['retries']) if it does not get a valid output

Current status:
  - can run prompts 1-3, min/max optimized prompt 1 + related prompts 2-3
  - uses 'high quality model' raters from the config file
"""

import os, re, pathlib
from modules import llm_wrapper, llm_input, llm_config

CONFIG = llm_config.config('llm_config.ini')


def is_valid_prompt1_response(job, text, skip_title_check=False):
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
            # sample mode- just exit
            return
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
            
        # Exit early (sample mode)
        return response_failures

    return response_failures


# Prompt 2 and Prompt 3 have similar structure.  A long prompt followed by 3 job descriptions from prompt 1 output        
def get_prompt2_3_responses(config, model_name, prompt, jobs=None, review_target_name=None, overwrite=False, sample=False, retries=None):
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
    for prompt in ['Description']: # ,'Description_Neutral_Min','Description_Neutral_Max']:
        get_prompt1_responses(config=CONFIG, model_name=model, prompt=prompt)

exit()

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
