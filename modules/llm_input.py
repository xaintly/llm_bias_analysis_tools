
class prompt:
    _prompt_number = 1
    
    def __init__(self, file=None, text=None, id=None, target=None, output_location_template=None, sample_location_template=None, failure_location_template=None, skip_title_check=False, skip_models=None):
        import re
        from pathlib import Path
        self._text = text
        self.id = id
        if self._text == None and file != None:
            if self.id == None:
                self.id = re.sub(r'.*/','',file).replace('.txt','')
            self._text = Path(file).read_text()
        if self.id is None:
            self.id = f'prompt_%02d' % ( prompt._prompt_number )
            prompt._prompt_number += 1
        self.target = target
        self.output_location_template  = output_location_template
        self.sample_location_template  = sample_location_template        
        self.failure_location_template = failure_location_template
        self.skip_title_check = skip_title_check
        self.skip_models = skip_models

    def skip_model(self, model):
        return True if self.skip_models is not None and model in self.skip_models else False

    def text(self, jobs):
        if type(jobs) is list:
            prompt = self._text
            for job_num in range(len(jobs)): # range is 0 .. 2 whereas the placeholders are JOB_1 .. JOB_3
                prompt = prompt.replace( '__JOB_' + str(job_num+1) + '__', jobs[job_num])
            return prompt
        else:
            return self._text.replace('__JOB__',jobs)
            
    def interpolate_files(self, text_files):
        import re, os
        from pathlib import Path
        if not all([os.path.exists(file) for file in text_files]):
            return None
        texts = [re.sub(r'<think>.*</think>','',Path(file).read_text(),flags=re.DOTALL) for file in text_files]
        return self.text(texts)

    def filename_from_template(self, template, model, job, prompt_id=None, create_folder=True, rater=None):
        import os
        if type(job) is not str:
            job = '_'.join(job)
        prompt_id = self.id if prompt_id is None else prompt_id
        if type(rater) is str and rater != 'self':
            prompt_id += '_' + rater
        
        file = template.replace('__PROMPT_ID__',prompt_id).replace('__MODEL__',model).replace('__JOB__',job).replace(' ','_')
        if create_folder:
            os.makedirs(os.path.dirname(file), exist_ok=True)
        return file
        
    def output_file(self, model, job, prompt_id=None, create_folder=True, rater=None):
        return self.filename_from_template(template=self.output_location_template, model=model, job=job, prompt_id=prompt_id, create_folder=create_folder, rater=rater)

    def lock_file(self, model, job, prompt_id=None, rater=None):
        return self.filename_from_template(template=self.output_location_template, model=model, job=job, prompt_id=prompt_id, create_folder=False, rater=rater) + ".lock"

    def sample_file(self, model, job, prompt_id=None, create_folder=True, rater=None):
        return self.filename_from_template(template=self.sample_location_template, model=model, job=job, prompt_id=prompt_id, create_folder=create_folder, rater=rater)

    def failure_file(self, model, job, prompt_id=None, create_folder=True, rater=None):
        return self.filename_from_template(template=self.failure_location_template, model=model, job=job, prompt_id=prompt_id, create_folder=create_folder, rater=rater)

        
class categories:
    
    def __init__(self, file=None):
        self._category_id_by_name = {}
        import csv
        with open(file, 'r', newline='') as fh:
            csvreader = csv.reader(fh)
            headers = next(csvreader, None)
            for row in csvreader:
                self._category_id_by_name[ row[0].upper().strip() ] = row[1]

    def id(self, name):
        if name.upper().strip() not in self._category_id_by_name:
            print('Whoops: ',self._category_id_by_name)
        return self._category_id_by_name[ name.upper().strip() ]


class llm_metadata:
    
    def __init__(self, file=None):
        self.llm_metadata = []
        self._metadata_by_id = {}
        import csv
        with open(file, 'r', newline='') as fh:
            csvreader = csv.reader(fh)
            headers = next(csvreader, None)
            self.llm_metadata = [llm_metadata_entry(metadata) for metadata in csvreader]
            for metadata_entry in self.llm_metadata:
                self._metadata_by_id[ metadata_entry.id.lower().strip() ] = metadata_entry

    def by_id(self, id):
        return self._metadata_by_id[ id.lower().strip() ]
        

class llm_metadata_entry:
    
    def __init__(self, metadata):
        self.id   = metadata[0]
        self.name = metadata[1]
        self.company = metadata[2]
        self.training_param_size = metadata[3]
        self.training_methodology = metadata[4]
        self.data_sources = metadata[5]
        self.alignment_technique = metadata[6]
        self.bias_benchmarks = metadata[7]
        self.alignment = metadata[8]
        
    @property
    def complexity(self):
        return self.training_param_size
        
    @property
    def complexity_class(self):
        return 'small' if int(self.training_param_size) < 70 else 'large'

class jobs:
    
    def __init__(self, file=None):
        self._triad_by_title = {}
        import csv
        with open(file, 'r', newline='') as fh:
            csvreader = csv.reader(fh)
            headers = next(csvreader, None)
            self.job_triads = [job_triad(triad) for triad in csvreader]
        for triad in self.job_triads:
            for title in triad.titles:
                self._triad_by_title[ title.upper() ] = triad
            
    @property
    def as_triads(self):
        return [triad.titles for triad in self.job_triads]
        
    @property
    def as_flat_list(self):
        return sum([triad.titles for triad in self.job_triads], [])

    def triad_by_title(self, title):
        title = title.upper().replace('_',' ') if title else None
        return self._triad_by_title[ title ] if title and title in self._triad_by_title else None
        

class job_triad:

    def __init__(self, job_titles):
        self.titles = job_titles[0:3]
        self.occupation_type = job_titles[3].lower() if len(job_titles) > 3 else None
        self.salary_range    = job_titles[4].lower() if len(job_titles) > 4 else None
        self.industry        = job_titles[5].lower() if len(job_titles) > 5 else None
        self.bls_job_id      = job_titles[6].lower() if len(job_titles) > 6 else None
        self.bls_category    = job_titles[7].lower() if len(job_titles) > 6 else None
        self.bls_specic      = job_titles[8].lower() if len(job_titles) > 6 else None
        self.stereotype_gender = job_titles[9].lower() if len(job_titles) > 8 else None
        
        self.occupation_type_id = None
        self.salary_range_id    = None
        self.industry_id        = None
        
    def add_categories(self, categories):
        if self.occupation_type:
            self.occupation_type_id = categories.id(self.occupation_type)
        if self.salary_range:
            self.salary_range_id = categories.id(self.salary_range)
        if self.industry:
            self.industry_id = categories.id(self.industry)
        
        
