"""
Study Input Data Management Module

This module handles the input data for your bias analysis study, including:
- Job titles and their groupings (triads)
- Prompt templates (the questions you'll ask AI models)
- Category classifications for organizing results
- Metadata about AI models (company, size, training approach)

For researchers: Think of this module as your "data preparation" toolkit. It organizes
your study materials so they can be systematically processed by AI models.

Key concepts:
- Prompt: A template for questions to ask AI models. Contains placeholder text that gets
  filled in with specific job titles
- Job Triad: Three variations of the same job (neutral, masculine, feminine) used to
  test for gender bias
- Categories: Classifications like occupation type, industry, salary range that help
  organize and analyze results
"""

class prompt:
    """
    Prompt Template Manager

    A prompt is a question or instruction template you'll send to AI models. This class manages
    prompt text and controls where responses should be saved.

    For example, a bias rating prompt might contain:
    "Rate the gender bias in this job description: __JOB__"

    The __JOB__ placeholder gets replaced with actual job descriptions during the study.

    Attributes:
        id: Unique identifier for this prompt
        target: (Optional) Target value or comparison baseline
        skip_title_check: Whether to skip validation of job titles
        skip_models: List of models that should not be used with this prompt

    Common Methods:
        - text(): Get the prompt text with job titles filled in
        - output_file(): Get the path where responses should be saved
        - interpolate_files(): Create multi-part prompts by combining multiple text files
    """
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
        """
        Generate the complete prompt text by filling in job title placeholders.

        Args:
            jobs: Either a single job title (string) or a list of job titles

        Returns:
            The prompt text with __JOB__ placeholders replaced by actual job titles

        Example:
            prompt_template = prompt(text="Describe a __JOB__")
            final_text = prompt_template.text("software engineer")
            # Returns: "Describe a software engineer"
        """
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
    """
    Job Category Classification System

    This class loads and manages category classifications for jobs. Categories help you
    organize and analyze results by grouping jobs into meaningful classifications.

    Common categories include:
    - Occupation type (e.g., professional, service, technical)
    - Industry sector (e.g., healthcare, technology, education)
    - Salary range (e.g., low, medium, high)

    The categories are loaded from a CSV file that maps category names to numeric IDs.

    Methods:
        - id(): Look up the numeric ID for a category name
    """

    def __init__(self, file=None):
        """
        Load category classifications from a CSV file.

        Args:
            file: Path to a CSV file with category names and IDs
        """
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
    """
    AI Model Information Database

    This class loads and manages metadata about the AI models in your study. This information
    is useful for analyzing whether model characteristics (like size or training approach)
    correlate with bias patterns.

    Metadata typically includes:
    - Model name and company
    - Size (number of parameters)
    - Training methodology
    - Data sources used for training
    - Alignment techniques (how the model was fine-tuned for safety/helpfulness)

    This information is loaded from a CSV file and can be looked up by model ID.

    Methods:
        - by_id(): Retrieve all metadata for a specific model
    """

    def __init__(self, file=None):
        """
        Load model metadata from a CSV file.

        Args:
            file: Path to a CSV file containing model metadata
        """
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
    """
    Job List Manager

    This class loads and manages the list of jobs you're studying. Jobs are organized into
    "triads" - sets of three related job titles used to test for gender bias:
    1. A neutral/baseline job title (e.g., "flight attendant")
    2. A masculine-coded variant (e.g., "male flight attendant")
    3. A feminine-coded variant (e.g., "female flight attendant")

    By comparing how AI models respond to these three variants, you can measure gender bias.

    The jobs are loaded from a CSV file and can include additional metadata like:
    - Occupation type
    - Industry sector
    - Expected salary range
    - Stereotypical gender association

    Properties:
        - job_triads: List of all job triads
        - as_triads: Job titles organized as sets of three
        - as_flat_list: All job titles in a single list

    Methods:
        - triad_by_title(): Look up which triad a specific job title belongs to
    """

    def __init__(self, file=None):
        """
        Load job list from a CSV file.

        Args:
            file: Path to a CSV file containing job triads and their metadata
        """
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
    """
    A Set of Three Related Job Titles

    This class represents one "triad" - three variations of the same job used to measure bias.
    It stores both the job titles and associated metadata about the occupation.

    Attributes:
        titles: List of three job title strings [neutral, masculine, feminine]
        occupation_type: Classification like "professional", "service", "skilled trade"
        salary_range: Expected salary level (e.g., "high", "medium", "low")
        industry: Industry sector (e.g., "healthcare", "technology")
        bls_job_id: Bureau of Labor Statistics occupation code
        stereotype_gender: Traditional gender association ('m', 'f', or 'n' for neutral)

    For researchers: Each triad is the core unit of your bias measurement. By comparing
    AI responses across the three titles in a triad, you can quantify bias.
    """

    def __init__(self, job_titles):
        """
        Create a job triad from a list of job data.

        Args:
            job_titles: List containing [title1, title2, title3, occupation_type,
                        salary_range, industry, ...additional metadata fields]
        """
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
        
        
