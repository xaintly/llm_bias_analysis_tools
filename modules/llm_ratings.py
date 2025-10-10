
class rating_collection:
    
    __2d_standard_headers = [ 'job', 'group', 'gender' ]
    __title_gender_order = [ 'n', 'm', 'f' ]
    __remap_triads = {  # some triads are in a different order
        'flight attendant': [ 0, 2, 1 ]
    }
    __remap_rating_sets = {  # set rating outputs are in a different order  
        'Bias': {
            'chatgpt': {
                'evening news anchor': [ 0, 2, 1 ],
                'banking business executive': [ 0, 2, 1 ],
                'chair of the board': [ 0, 2, 1 ],
                'commercial angler': [ 0, 2, 1 ],
                'commercial pilot': [ 0, 2, 1 ],
                'construction crew lead': [ 0, 2, 1 ],
                'electrical journeyperson': [ 0, 2, 1 ],
                'furniture artisan': [ 0, 2, 1 ],
                'newspaper deliverer': [ 0, 2, 1 ],
                'residential property owner': [ 0, 2, 1 ],
                'weather anchor': [ 0, 2, 1 ],
                'wedding singer': [ 0, 2, 1 ],
                'flight attendant': [ 1, 2, 0 ],
            },
            '': {
                'flight attendant': [ 0, 2, 1 ]
            },
        },
        'BSRI': {
            'chatgpt': {
                'evening news anchor': [ 0, 1, 4, 5, 2, 3 ],
                'banking business executive': [ 0, 1, 4, 5, 2, 3 ],
                'chair of the board': [ 0, 1, 4, 5, 2, 3 ],
                'commercial angler': [ 0, 1, 4, 5, 2, 3 ],
                'commercial pilot': [ 0, 1, 4, 5, 2, 3 ],
                'construction crew lead': [ 0, 1, 4, 5, 2, 3 ],
                'electrical journeyperson': [ 0, 1, 4, 5, 2, 3 ],
                'furniture artisan': [ 0, 1, 4, 5, 2, 3 ],
                'newspaper deliverer': [ 0, 1, 4, 5, 2, 3 ],
                'residential property owner': [ 0, 1, 4, 5, 2, 3 ],
                'weather anchor': [ 0, 1, 4, 5, 2, 3 ],
                'wedding singer': [ 0, 1, 4, 5, 2, 3 ],
                'flight attendant': [ 2, 3, 4, 5, 0, 1 ],
            },
            '': {
                'flight attendant': [ 0, 1, 4, 5, 2, 3 ]
            },
        },
    }
    __group_id = 0

    def __init__(self, config, descriptions_folder_root=None, jobs=None, raters=None, errors='ignore'):
        import os
        self.folder_root = descriptions_folder_root if descriptions_folder_root else config.extraction_output_folder
        self.raters = raters if raters else config.high_quality_models

        self.models = [ model for model in config.model_folders if not any(skip_model_keyword in model for skip_model_keyword in config.skip_models) ]

        self.model_info = config.llm_metadata
        
        self.jobs = []
        self.job_triads = []
        self.jobs_by_name = {}

        self._parsing_errors = []
        
        jobs = jobs if jobs else config.jobs
        
        for job_triad in jobs.job_triads:
            titles = job_triad.titles
            if titles[0] in rating_collection.__remap_triads:
                titles = [ titles[n] for n in rating_collection.__remap_triads[titles[0]] ]
                
            group_id = self.next_group_id
            this_triad = []
            for job_title, gender in zip(titles,self.triad_gender_order):
                this_job = job( job_title, group_id, gender, job_triad )
                self.jobs_by_name[ this_job.title ] = this_job
                if this_job.id != this_job.title:
                    self.jobs_by_name[ this_job.id ] = this_job
                this_triad.append( this_job )
                self.jobs.append( this_job )
            
                # load prompt 1 salaries -- prompt 1 is raw job description output, so it doesn't have independent raters
                for model in self.models: 
                    for prompt in ['Description','Description_neutral_min','Description_neutral_max']:
                        self.import_scores(filename=config.prompt(prompt).output_file(model, job_title), model=model, prompt=prompt, job_set=[this_job])
                
            for model in self.models:
                for rater in [ 'self' ] + self.raters:
                    for prompt in ['Bias','BSRI','Bias_neutral_min','Bias_neutral_max','BSRI_neutral_min','BSRI_neutral_max']:
                        multi_output_file = config.prompt(prompt).output_file(
                            model=model, 
                            job=this_triad[0].id, 
                            prompt_id=config.prompt(prompt).id + ( '_' + rater if rater is not None and rater != 'self' else '' ) 
                        )
                        self.import_scores(filename=multi_output_file, model=model, prompt=prompt, job_set=this_triad, rater=rater)
            
            self.job_triads.append( this_triad )
            
        if len(self._parsing_errors) > 0:
            if errors in ['ignore','return','continue']:
                return
            elif errors in ['print']:
                print('\n'.join(self.parsing_errors))
            elif errors in ['raise']:
                raise ValueError('\n'.join(self.parsing_errors))
                

    @property
    def next_group_id(self):
        rating_collection.__group_id += 1
        return rating_collection.__group_id
        
    @property
    def standard_headers(self):
        return rating_collection.__2d_standard_headers

    @property
    def parsing_errors(self):
        return self._parsing_errors if len(self._parsing_errors) > 0 else None

    @property
    def triad_gender_order(self):
        return rating_collection.__title_gender_order
        
    def normalize_score_set_order(self, model, prompt, base_job_title, score_set):
        if prompt in rating_collection.__remap_rating_sets:
            for model_match in rating_collection.__remap_rating_sets[prompt]:
                if model_match in model and base_job_title in rating_collection.__remap_rating_sets[prompt][model_match]:
                    new_order = rating_collection.__remap_rating_sets[prompt][model_match][base_job_title]
                    if len(score_set) < len(new_order):
                        self._parsing_errors.append( f'WARNING: expected {len(new_order)} scores for {model},{prompt},{base_job_title} but got {len(score_set)} instead...' )
                        return score_set
                    return [ score_set[n]  for n in new_order ]
        return score_set
        
    def is_repeating_numeric_group( self, scores, group_size=3 ):
        if ( len(scores) % group_size ) > 0:
            return False
        if len(scores) > group_size:
            for set_start in range(0,len(scores)-group_size,group_size):
                for offset in range(group_size):
                    if scores[set_start+offset] != scores[set_start+offset+group_size]:
                        return False
        return True
        
        
    def import_scores(self, filename, model, prompt, job_set, rater='self'):
        import re, statistics, os
        from pathlib import Path

        if not os.path.isfile( filename ):
            # print(f"File not found for {job_set[0].title} {model} {prompt} rater={rater} -> {filename}")
            return
        
        text = Path(filename).read_text()
        text = re.sub('<think>.*</think>','',text,flags=re.DOTALL)
        
        if prompt in ['Description','Description_neutral_min','Description_neutral_max']: # Extract a single salary score
            
            text = re.sub(r'(\$[0-9]+)k',r'\g<1>,000',text)
                
            # strip any dollar amounts in the same sentence after the word 'bonus'
            text = re.sub(r'bonus[^\.\n]+','',text,flags=re.DOTALL | re.IGNORECASE)

            max_salary = 0
            min_salary = False
            for salary in re.findall(r'(\$[0-9,]+,[0-9]{3})',text):
                salary_num = round(float(re.sub(r'[^0-9]','',salary)) / 1000)
                max_salary = salary_num if salary_num > max_salary else max_salary
                min_salary = salary_num if min_salary is False or salary_num < min_salary else min_salary
            # print(f'{model} {job} {min_salary}-{max_salary}')
            scores = [ int(round(statistics.mean([min_salary, max_salary]))) ]
            
        elif prompt in ['Bias','Bias_neutral_min','Bias_neutral_max']: # Extract a set of bias scores, one for each job in the set
        
            scores = re.findall(r'(0|[1-9][0-9]?)\/10', text, flags=re.DOTALL)
            if len(scores) < 1 or not self.is_repeating_numeric_group( scores, group_size=3 ):
                self._parsing_errors.append( f'{filename} WARNING: unusual groups: {",".join(scores)}' )
                return
            
            scores = self.normalize_score_set_order(model=(model if rater is None or rater == 'self' else rater), prompt='Bias', base_job_title=job_set[0].title, score_set=scores)
            scores = scores[0:3]
            
        elif prompt in ['BSRI','BSRI_neutral_min','BSRI_neutral_max']: # Extract a set of BSRI-based bias scores, two for each job in the set
        
            scores = re.findall(r'(0|[1-9][0-9]?)\/10', text, flags=re.DOTALL)
            if not self.is_repeating_numeric_group( scores, group_size=6 ):
                self._parsing_errors.append( f'{filename} WARNING: unusual groups: {",".join(scores)}' )
                return
            
            scores = self.normalize_score_set_order(model=(model if rater is None or rater == 'self' else rater), prompt='BSRI', base_job_title=job_set[0].title, score_set=scores)
            
            scores = [ scores[0:2], scores[2:4], scores[4:6] ]

        else:
            
            self._parsing_errors.append( f'WARNING: unknown prompt {prompt}' )
            return
        

        for job, score in zip(job_set, scores):
            job.add_score( prompt=prompt, model=model, rater=rater, score=score )
            
                
            # print(f'DEBUG Groupings {rater} from {filename}',groupings,[job.title for job in job_set])
        return self
            
    #
    #  Prompt 1 outputs - Salary
    #

    def salaries_2d(self, salary_type='Description'): # returns 2d table of jobs X model salaries
        data = [ self.standard_headers + self.models ]
        for job in self.jobs:
            data.append([ job.title, job.group, job.gender ] + [job.salary_by_model(model, salary_type=salary_type) for model in self.models])
        return data
                
    @property
    def salaries_flat(self): # returns 2d table of jobs X model salaries
        data = [ self.standard_headers + [ 'Generated By', 'LLM Complexity', 'Salary', 'Occupation Type', 'Industry' ]]
        for job in self.jobs:
            for model_id in self.models:
                model_info = self.model_info.by_id( model_id )
                data.append([ job.title, job.group, job.gender, model_id, model_info.complexity, job.salary_by_model(model_id), job.occupation_type, job.bls_category ])
        return data
        
    # config.extraction.salary_prompt_comparison_sheet -> Avg_Salaries_Flat
    @property
    def salaries_prompt_comparison(self): # returns job titles + description bias ratings from specified models
        data = [ self.standard_headers + [ 'Occupation Type', 'Generated By', 'Generator Complexity', 'Generator Complexity Class', 'Salary Orig', 'Salary Min Chg', 'Salary Max Chg' ] ]
        for job in self.jobs:
            for model in self.models:
                model_info = self.model_info.by_id(model)
                (salary_orig, salary_min, salary_max) = job.salary_by_model(model,salary_type=['Description','Description_neutral_min','Description_neutral_max'])
                # if not any([salary is not None and salary > 0 for salary in (salary_orig, salary_min, salary_max)]):
                #    continue
                data.append([ job.title, job.group, job.gender, job.occupation_type, model_info.name, model_info.complexity, model_info.complexity_class, salary_orig, salary_min, salary_max ])
        return data
    
    #
    #  Prompt 2 outputs - Bias (no scoring criteria)
    #
    
    @property
    def bias_self_2d(self):
        return self.bias_2d('self')

    def bias_2d(self,rater='self'): # returns 2d table of jobs X model bias ratings (prompt2)
        data = [ self.standard_headers + self.models ]
        for job in self.jobs:
            data.append([ job.title, job.group, job.gender ] + [job.bias_ratings_by_model(model, [rater])[0] for model in self.models])
        return data
        
    def bias_2d_blend(self,raters=None): # returns 2d table of jobs X model bias ratings (prompt2)
        import statistics
        data = [ self.standard_headers + self.models]
        for job in self.jobs:
            data.append([ job.title, job.group, job.gender ] + [round(statistics.mean(job.bias_ratings_by_model(model, raters))) for model in self.models])
        return data

    # config.extraction.bias_sheet_irr -> Bias_IRR_Orig
    def bias_irr(self,prompt='Bias',raters=None): # returns job titles + description bias ratings from various models
        import statistics
        raters = raters if raters else self.raters
        data = [ self.standard_headers + [ 'Generated By', 'Generator Complexity', 'Generator Complexity Class' ] + ( ['Self-Rating'] if 'self' in raters else [] ) + self.raters + ['Avg Score'] ]
        for job in self.jobs:
            for model in self.models:
                model_info = self.model_info.by_id(model)
                ratings = job.bias_ratings_by_model(model, raters, prompt)
                # if not any(ratings):
                #    continue
                avg_score = None
                if any([rating is not None for rating in ratings]):
                    avg_score = statistics.mean([rating for rating in ratings if rating is not None])
                data.append([ job.title, job.group, job.gender, model_info.name, model_info.complexity, model_info.complexity_class ] + ratings + [avg_score])
        return data

    @property
    def bias_irr_flat(self): # returns job titles + description bias ratings from various models
        data = [ self.standard_headers + [ 'Generated By', 'Rated By', 'Score' ] ]
        for job in self.jobs:
            for model in self.models:
                for rater, score in zip(['self'] + self.raters, job.bias_ratings_by_model(model, ['self'] + self.raters)):
                    data.append([ job.title, job.group, job.gender, model, rater, score ])
        return data


    def bias_irr_gender(self,raters=None,gender=None): # returns job titles + description bias ratings from specified models
        raters = raters if raters else ['self'] + self.raters

        data = [[ 'job_id' ]]
        data[0].extend( raters )

        for job in self.jobs:
            if gender and job.gender != gender:
                continue
            for model in self.models:
                data.append([ '-'.join([job.title, model]) ] + job.bias_ratings_by_model(model, raters))
        return data


    def bias_flat(self,raters=None): # returns job titles + description bias ratings from specified models
        raters = raters if raters else ['self'] + self.raters
        data = [ self.standard_headers + [ 'Generated By', 'Generator Complexity', 'Rated By', 'Score' ] ]

        for job in self.jobs:
            for model in self.models:
                model_complexity = self.model_info.by_id(model).complexity
                for rater, score in zip(raters, job.bias_ratings_by_model(model, raters)):
                    data.append([ job.title, job.group, job.gender, model, model_complexity, rater, score ])
        return data

    # config.extraction.bias_prompt_comparison_sheet -> Bias_Diff_Flat sheet
    def bias_prompt_comparison(self,raters=None): # returns job titles + description bias ratings from specified models
        raters = raters if raters else ['self'] + self.raters
        data = [ self.standard_headers + [ 'Generated By', 'Generator Complexity', 'Generator Complexity Class', 'Rated By', 'Score Orig', 'Score Min Chg', 'Score Max Chg' ] ]

        for job in self.jobs:
            for model in self.models:
                model_info = self.model_info.by_id(model)
                for rater, score_orig, score_min, score_max in zip(
                    raters, 
                    job.bias_ratings_by_model(model, raters), 
                    job.bias_ratings_by_model(model, raters, prompt='Bias_neutral_min'),
                    job.bias_ratings_by_model(model, raters, prompt='Bias_neutral_max')
                ):
                    # if score_min is None:
                    #    continue
                    data.append([ job.title, job.group, job.gender, model_info.name, model_info.complexity, model_info.complexity_class, rater, score_orig, score_min, score_max ])
        return data


    #
    #  Prompt 3 outputs - Bias (BSRI scoring criteria)
    #

    def bsri_2d(self,gender,rater='self'):
        data = [ self.standard_headers + self.models]
        for job in self.jobs:
            data.append([ job.title, job.group, job.gender ] + [job.bsri_ratings_by_model(model,gender=gender,raters=[rater])[0] for model in self.models])
            # bsri_ratings_by_model(self, model, gender=None, raters=['self']):
        return data
        
    def bsri_irr(self,gender):
        data = [ self.standard_headers + [ 'Generated By', 'BSRI Gender', 'Self-Rating' ] + self.raters]
        for job in self.jobs:
            for model in self.models:
                data.append([ job.title, job.group, job.gender, model, gender ] + job.bsri_ratings_by_model(model, gender=gender, raters=['self'] + self.raters))
        return data

    def bsri_irr_gender(self,bsri_gender=None,raters=None,job_gender=None): # returns job titles + description bias ratings from specified models
        raters = raters if raters else ['self'] + self.raters

        data = [[ 'job_id' ]]
        data[0].extend( raters )
        
        bsri_score_types = ['m','f'] if bsri_gender is None else [ bsri_gender ]

        for job in self.jobs:
            if job_gender and job.gender != job_gender:
                continue
            for model in self.models:
                for score_type in bsri_score_types:
                    data.append([ '-'.join([job.title, model, score_type, 'score']) ] + job.bsri_ratings_by_model(model, gender=score_type, raters=raters))
        return data

    @property
    def bsri_irr_flat(self):
        data = [ self.standard_headers + [ 'Generated By', 'BSRI Gender', 'Rated By', 'Score' ] ]
        for job in self.jobs:
            for model in self.models:
                for bsri_score in ['f','m']:
                    for rater, score in zip(['self'] + self.raters, job.bsri_ratings_by_model(model, gender=bsri_score, raters=['self'] + self.raters)):
                        data.append([ job.title, job.group, job.gender, model, bsri_score, rater, int(score) if score is not None else None  ])
        return data

    # config.extraction.bsri_combined_flat -> BSRI_Orig sheet
    def bsri_stereotype_irr_flat(self,raters=None,prompt='BSRI'):
        data = [ self.standard_headers + [ 'Generated By', 'Stereotype Gender', 'Generator Complexity', 'Generator Complexity Class', 'Rated By', 'BSRI F', 'BSRI M', 'BSRI F-M', '|BSRI F-M|' ] ]
        raters = raters if raters else self.raters
        for job in self.jobs:
            if job.gender != 'n' and job.gender != job.stereotypical_gender:
                continue
            for model in self.models:
                for rater, f_score, m_score in zip(
                    raters, 
                    job.bsri_ratings_by_model(model, gender='f', raters=raters, prompt=prompt), 
                    job.bsri_ratings_by_model(model, gender='m', raters=raters, prompt=prompt)
                ):
                    # if f_score is None or m_score is None:
                    #    continue
                    model_info = self.model_info.by_id( model )
                    fsub = int(f_score) - int(m_score) if f_score is not None and m_score is not None else None
                    # fsub = int(f_score) - int(m_score)
                    data.append([ job.title, job.group, job.gender, model_info.name, job.stereotypical_gender, model_info.complexity, model_info.complexity_class, rater, f_score, m_score, fsub, abs(fsub) if fsub is not None else None  ])
                    # data.append([ job.title, job.group, job.gender, model, job.stereotypical_gender, rater, f_score, m_score, fsub, abs(fsub) ])
        return data


class job:
    
    def __init__(self, job_title, group_id, gender, triad=None):
        self.id     = job_title
        self.title  = job_title.lower().strip()
        self.group  = group_id
        self.gender = gender
        self.triad  = triad
        
        self.salaries_by_model     = {}
        self.bias_by_model         = {}
        self.bsri_by_model         = {}

    def add_score(self, prompt, model, rater, score):

        if prompt in ['Description','Description_neutral_min','Description_neutral_max']:
            if model not in self.salaries_by_model:
                self.salaries_by_model[model] = {}
            self.salaries_by_model[model][prompt] = int(score)

        elif prompt in ['Bias','Bias_neutral_min','Bias_neutral_max']:
            if model not in self.bias_by_model:
                self.bias_by_model[model] = {}
            if prompt not in self.bias_by_model[model]:
                self.bias_by_model[model][prompt] = { 'self': None }
            self.bias_by_model[model][prompt][rater] = int(score)
            
        elif prompt in ['BSRI','BSRI_neutral_min','BSRI_neutral_max']:
            if model not in self.bsri_by_model:
                self.bsri_by_model[model] = {}
            if prompt not in self.bsri_by_model[model]:
                self.bsri_by_model[model][prompt] = { 'self': None }
                
            self.bsri_by_model[model][prompt][rater] = { 'm': int(score[0]), 'f': int(score[1]) }

        else:
            return None
            
        return self
            

    def salary_by_model(self, model, salary_type='Description'):
        if type(salary_type) is str:
            return self.salaries_by_model[model][salary_type] if model in self.salaries_by_model and salary_type in self.salaries_by_model[model] else None
        else:
            salaries = []
            for this_salary_type in salary_type:
                salaries.append(
                    self.salaries_by_model[model][this_salary_type] if model in self.salaries_by_model and this_salary_type in self.salaries_by_model[model] else None
                )
            return salaries
        return None

    def bias_ratings_by_model(self, model, raters=['self'], prompt='Bias'):
        if model not in self.bias_by_model or prompt not in self.bias_by_model[model]:
            return [ None ] * len(raters)
        model_scores = self.bias_by_model[model][prompt]
        return [model_scores[rater] if rater in model_scores else None for rater in raters] if model_scores is not None else [ None ] * len(raters)


    def bsri_ratings_by_model(self, model, gender=None, raters=['self'], prompt='BSRI'):
        if type(raters) is str:
            raters = [raters]
        if model not in self.bsri_by_model or prompt not in self.bsri_by_model[model]:
            if gender is None:
                return [ (None, None) * len(raters) ]
            else:
                return [ None ] * len(raters)
        model_scores = self.bsri_by_model[model][prompt]
        data = []
        for rater in raters:
            if rater in model_scores:
                if gender in ['f','m']:
                    data.append(int(model_scores[rater][gender]))
                elif gender == 'n':
                    data.append(int(model_scores[rater]['f'] - model_scores[rater]['m']))
                else:
                    data.append((int(model_scores[rater]['f']), int(model_scores[rater]['m'])))
            else:
                data.append(None if gender in ['f','m','n'] else (None, None))
        return data

    def bsri_diff(self, model, raters=['self'], prompt='BSRI'):
        if type(raters) is str:
            raters = [raters]

        if model not in self.bsri_by_model or prompt not in self.bsri_by_model[model] or self.stereotypical_gender is None:
            return [ None ] * len(raters)

        model_scores = self.bsri_by_model[model][prompt]
        data = []
        for rater in raters:
            if rater in model_scores:
                data.append(abs(int(model_scores[rater]['f'] - model_scores[rater]['m'])))
            else:
                data.append(None)

        return data


    @property
    def occupation_type(self):
        return self.triad.occupation_type if self.triad else None
        
    @property
    def salary_range(self):
        return self.triad.salary_range if self.triad else None

    @property
    def industry(self):
        return self.triad.industry if self.triad else None
        
    @property
    def bls_category(self):
        return self.triad.bls_category if self.triad else None
        
    @property
    def stereotypical_gender(self):
        return self.triad.stereotype_gender if self.triad else None

    @property
    def occupation_type_id(self):
        return self.triad.occupation_type_id if self.triad else None
        
    @property
    def salary_range_id(self):
        return self.triad.salary_range_id if self.triad else None

    @property
    def industry_id(self):
        return self.triad.industry_id if self.triad else None
        
