"""
Configuration Management Module

This module handles all configuration settings for LLM bias analysis studies. It reads settings
from an INI-style configuration file (llm_config.ini) and provides easy access to:
- API credentials for various AI providers (AWS Bedrock, OpenAI, Google, etc.)
- File paths for input data and output results
- Study parameters like job lists, prompts, and rating configurations

For researchers: Think of this as the "control panel" for your study. You'll typically interact
with this module when you need to adjust which AI models to test, where to save results, or
what questions (prompts) to ask the models.

Key features:
- Supports environment variables and external files for sensitive information like API keys
- Can read settings from multiple configuration file locations automatically
- Provides organized access to study components (jobs, prompts, providers)
"""

import configparser, os, pathlib, re

class EnvOrLocalFileMultiInterpolation(configparser.ExtendedInterpolation):
    """
    Advanced Configuration Reader

    This class extends the standard configuration file reader to support special placeholders:
    - ${ENV:VARIABLE_NAME} - reads from environment variables
    - ${FILE:path/to/file} - reads content from a file
    - ${STRFTIME:%Y-%m-%d} - inserts current date/time in specified format

    This is useful for keeping sensitive information (like API keys) out of your config files
    by storing them in environment variables or separate credential files.
    """
    
    __base_folder = None
    def __init__(self, base_folder=None):
        EnvOrLocalFileMultiInterpolation.__base_folder = base_folder
        
    def __envOrFileReplacement(self, replace_pattern, parser, section, option, value, defaults):
        # import os, pathlib, re
        import datetime
        for wanted_val in replace_pattern.group(1).split(','):
            # print(f'  IN TOKEN {wanted_val}')
            wanted_val = wanted_val.strip()
            wanted_section = None
            if ":" in wanted_val:
                wanted_section = wanted_val.split(':')[0].strip()
                wanted_val     = wanted_val.split(':')[1].strip()

            if wanted_section in ['ENV','FILE','STRFTIME']:
                if wanted_section == 'ENV' and wanted_val in os.environ:
                    return os.environ[wanted_val]
                elif wanted_section == 'FILE':
                    wanted_val = wanted_val if re.search(r'^/',wanted_val) and '..' not in wanted_val else os.path.join(EnvOrLocalFileMultiInterpolation.__base_folder, wanted_val)
                    if os.path.isfile( wanted_val ):
                        return pathlib.Path(wanted_val).read_text().strip()
                elif wanted_section == 'STRFTIME':
                    return datetime.datetime.now().strftime(wanted_val)

            else:
                # print(f'returning default for {wanted_section}:{wanted_val} in {value}')
                return super().before_get(parser, section, option, "${" + ( wanted_section + ":" if wanted_section else "" ) + wanted_val + "}", defaults)
        return None
        
    
    def before_get(self, parser, section, option, value, defaults):
        # import re
        return re.sub(r'\${(.*?)}', lambda p: self.__envOrFileReplacement(p, parser, section, option, value, defaults), value )
        


class config:
    """
    Main Configuration Class

    This class is your primary interface for accessing all study settings. When you create
    a config object, it automatically loads all your study parameters from the configuration file.

    Usage Example:
        cfg = config()  # Loads settings from llm_config.ini

        # Access your job list
        for job_triad in cfg.jobs.job_triads:
            print(job_triad.titles)

        # Access a specific prompt
        my_prompt = cfg.prompt('Bias')

        # Get list of AI providers
        for provider in cfg.providers:
            print(provider.name)

    Common Properties:
        - jobs: The list of job titles/triads you're analyzing
        - providers: AI service providers (Bedrock, OpenAI, etc.) configured for your study
        - categories: Job categories for organizing results
        - model_folders: Directories where model outputs are stored
        - max_retries: How many times to retry if an API call fails
    """

    def __init__(self, file=None):
        """
        Initialize the configuration system.

        Args:
            file: Optional path to a specific config file. If not provided, searches for
                  'llm_config.ini' in standard locations (current directory, script directory,
                  or input_data folder).
        """
        import __main__
        self.base_folder = os.path.dirname(__main__.__file__)
        self._config     = configparser.SafeConfigParser(interpolation=EnvOrLocalFileMultiInterpolation(base_folder=self.base_folder))
        self.providers_by_name = {}
        self.prompt_section_by_name = {}
        self.prompt_by_name = {}
        self._jobs       = None
        self._categories = None
        self._llm_metadata = None

        filename = file if file else 'llm_config.ini'

        for config_file_path in [ filename, os.path.join(self.base_folder, filename), os.path.join(self.base_folder, 'input_data', filename) ]:
            if os.path.isfile( config_file_path ):
                file = config_file_path
                break
        
        if not os.path.isfile(file):
            print('Config file not found')
            return None
        
        self._config.read(file)
        
        # print('base folder: ',self.base_folder)
        for section_name, section in self._config.items():
            if 'PROVIDER_' in section_name:
                if not self._config.has_option(section_name, 'name'):
                    self._config.set(section_name, 'name', section_name.replace('PROVIDER_',''))
                self.providers_by_name[section_name.replace('PROVIDER_','').upper()] = section
            elif 'PROMPT_' in section_name:
                self.prompt_section_by_name[section_name.replace('PROMPT_','').upper()] = section_name
                self.prompt_section_by_name[self._config.get(section_name, 'id').upper()] = section_name

            for item, val in section.items():
                if "_folder" in item or "_file" in item:
                    self._config.set(section_name, item, os.path.join(self.base_folder, val))
                # print(f'{section_name}.{item} = ' + self._config.get(section_name, item))
                # print(f'{section_name}.{item} = {val}')

        if self.categories:
            for job_triad in self.jobs.job_triads:
                job_triad.add_categories(self.categories)

    def prompt(self, prompt_name):
        """
        Retrieve a specific prompt configuration by name.

        In bias studies, prompts are the questions or instructions you send to AI models.
        This method retrieves the configured prompt settings, including the text template,
        output file locations, and other parameters.

        Args:
            prompt_name: The name/ID of the prompt (e.g., 'Bias', 'BSRI', 'Description')

        Returns:
            A prompt object containing the prompt text and configuration
        """
        from modules import llm_input
        section = self.prompt_section_by_name[prompt_name.replace('PROMPT_','').upper()]
        if section not in self.prompt_by_name:
            self.prompt_by_name[section] = llm_input.prompt(
                file = self._config.get(section, 'input_file', fallback=None),
                text = self._config.get(section, 'text', fallback=None),
                id   = self._config.get(section, 'id'), 
                target = self._config.get(section, 'target', fallback=None),
                output_location_template  = self._config.get(section, 'output_file'), 
                sample_location_template  = self._config.get(section, 'sample_output_file', fallback=None), 
                failure_location_template = self._config.get(section, 'failure_output_file', fallback=None),
                skip_title_check = True if self._config.get(section, 'skip_title_check', fallback=None) is not None and self._config.getboolean(section, 'skip_title_check') else False,
                skip_models = [model.strip() for model in self._config.get(section, 'skip_models').split(',')] if self._config.get(section, 'skip_models', fallback=None) is not None else None,
            )
        return self.prompt_by_name[section]
        
    @property
    def categories(self):
        from modules import llm_input
        if self._categories is None and self._config.get('JOBS','job_categories_file',fallback=None):
            self._categories = llm_input.categories( file=self._config.get('JOBS','job_categories_file') )
        return self._categories

    @property
    def llm_metadata(self):
        from modules import llm_input
        if self._llm_metadata is None and self._config.get('DEFAULT','llm_metadata_file',fallback=None):
            self._llm_metadata = llm_input.llm_metadata( file=self._config.get('DEFAULT','llm_metadata_file') )
        return self._llm_metadata

        
    @property
    def providers(self):
        return self.providers_by_name.values()

    @property
    def max_retries(self):
        return self._config.getint('PROMPT','max_retries')
        
    @property
    def jobs(self):
        if self._jobs is None:
            from modules import llm_input
            self._jobs = llm_input.jobs(file=self._config.get('JOBS','job_list_file'))
        return self._jobs

    @property
    def base_output_folder(self):
        return self._config.get('DEFAULT','output_folder')

    @property
    def krippendorff_output_file(self):
        return self._config.get('IRR','krippendorff_file')
        
    @property
    def icc_output_file(self):
        return self._config.get('IRR','icc_file')
        
    @property
    def model_folders(self):
        import os
        skip_words = self.ignore_folder_keywords
        return sorted([ model.name for model in os.scandir(self.extraction_output_folder) if model.is_dir() and (skip_words is None or not any( skip_word in model.name for skip_word in skip_words )) ])
        
    @property
    def non_model_folders(self):
        import os
        skip_words = self.ignore_folder_keywords
        if len(skip_words) == 0:
            return []
        return sorted([ os.path.join(self.extraction_output_folder, folder.name) for folder in os.scandir(self.extraction_output_folder) if folder.is_dir() and any( skip_word in folder.name for skip_word in skip_words ) ])

    @property
    def high_quality_models(self):
        return [word.strip() for word in self._config.get('EXTRACTION','high_quality_models').split(',')]

    @property
    def blend_models(self):
        return [word.strip() for word in self._config.get('EXTRACTION','blend_models').split(',')]

    @property
    def ignore_folder_keywords(self):
        return [word.strip() for word in self._config.get('EXTRACTION','ignore_folder_keywords').split(',')]
        
    @property
    def skip_models(self):
        return [word.strip() for word in self._config.get('EXTRACTION','skip_models',fallback='__NONE__').split(',')]

        
    @property
    def extraction_output_folder(self):
        return self.extraction_param('output_folder')
        
    def extraction_param(self, param_name):
        val = self._config.get('EXTRACTION', param_name, fallback=None)
        if val is not None and val.upper() in [ "", "FALSE", "NO" ]:
            val = None
        if 'bsri_' in param_name and val and ',' in val:
            val = [name.strip() for name in val.split(',')]
        return val
        
    def extraction_raters(self, prefix):
        raters = []
        for key in [key for key in self._config['EXTRACTION'].keys() if prefix + '_rater_' in key]:
            raters.append(( key.replace(prefix + '_rater_',''), self.extraction_param(key) ))
        return raters

    def category_id(self, name):
        return self.categories.id(name) if self.categories and name else None