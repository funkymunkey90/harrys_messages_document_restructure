#-------------------------------------------------
#   Imports
#-------------------------------------------------
import os
import sys
import logging
import threading
import json
from datetime import datetime
from typing import Optional, Any
from enum import Enum

#-------------------------------------------------
#   Enumerators
#-------------------------------------------------

class extra_logging_levels (Enum):
    BLANK = logging.WARNING - 1
    LINE = logging.WARNING - 2

#-------------------------------------------------
#   classes
#-------------------------------------------------

class blank_line_formatter (logging.Formatter):
    """Allows for a blank line to be added to the log file when needed"""
    def format (self, record):
        if record.levelno == extra_logging_levels.BLANK:
            return '\n'
        return super().format(record)
    
    
class log_manager (logging.Logger):
    """Single Class to handle all the diffrent logging tasks."""
    _instance = None
    _lock = threading.Lock()
    
    _log_level:int
    _log_formatter:logging.Formatter
    _log_name:str
    _output_directory:str
    
    def __new__(
        cls, 
        log_name:Optional[str]=None, 
        log_output_directory:Optional[str]=None, 
        log_level:int = logging.DEBUG, 
        *args, 
        **kwargs
    ):
        """Creates a new instance of the 'log_manager' class as an object"""  
        if log_name is None:
            log_name = f"main_log_{datetime.now().strftime("%Y%m%d")}.log"
        if log_output_directory is None:
            log_output_directory = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'logs')
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
                cls._output_directory = log_output_directory
                cls._log_name = log_name
                cls._log_level = log_level
            return cls._instance
        
    def __init__ (self, log_name:Optional[str]=None, log_output_directory:Optional[str]=None, log_level:int = logging.DEBUG):
        if getattr(self, "_initialized", False):
            return
        if log_name is None:
            log_name = self._log_name
        if log_output_directory is None:
            log_output_directory = self._output_directory
        os.makedirs(log_output_directory, exist_ok=True)
        _log_file_path = os.path.join(self._output_directory, self._log_name)
        super().__init__(_log_file_path)  # Properly initialize base Logger
        self._initialized = True
        _file_handler = logging.FileHandler(_log_file_path, mode='w', encoding='utf-8')
        _file_handler.setLevel(self._log_level)
        self._log_formatter = logging.Formatter("{asctime} | {levelname:<8s} | {funcName:<40} | {message}", datefmt = "%Y-%m-%d %H:%M:%S", style="{")
        self._blank_formatter = blank_line_formatter()
        _file_handler.setFormatter(self._log_formatter)
        self.addHandler(_file_handler)
        _stream_handler = logging.StreamHandler()
        _stream_handler.setLevel(logging.WARNING)
        _stream_handler.setFormatter(self._log_formatter)
        self.addHandler(_stream_handler)
        self.propagate = True
        

        
    @classmethod
    def get_instance(cls) -> "log_manager":
        "Returns a singlton intance of log_manager, ensuring only one is creaeted and used through the whole script."
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    def _log_with_data (self, level:int, message:Optional[str], data:Optional[Any], *args, **kwargs):
        """Appends and attaches any extra data to log meesage when saved to file or displayed in terminal"""
        
        def _foramt_val (val:Any, indent:int=0) -> str:
            """formats any of the standard values to a flat string"""
            _indent = indent * 2
            match val:
                case str():
                    return (f'"{val}"')
                case dict():
                    _dict_str:str = ' '*_indent+'{'
                    for (_k, _v) in val.items():
                        _dict_str += '\n'+' '*_indent+f"{_foramt_val(_k, _indent)} : {_foramt_val(_v, _indent)}"
                    _dict_str += '\n'+' '*_indent+'}'
                    return _dict_str
                case list():
                    _list_str = '['+','.join([_foramt_val(_e, _indent) for _e in val])+']'
                    return _list_str
                case _:
                    return str(val)
        
        if data is None:
            self.log(level, msg=message, *(),stacklevel=3,**kwargs)
        else:    
            _msg_str:str = ""
            if data is None and args:
                data, *args = args
            if data is not None:
                try:
                    if callable(data):
                        data = str(data)
                    if isinstance(data, (str, dict, list, int, float, bool)):
                        _msg_str = _foramt_val(data)
                    else:
                        _msg_str = json.dumps(data)
                except Exception as e:
                    _msg_str = str(data)
            self.log(level, msg=rf"{message} | {type(data)} : {_msg_str}", *(),stacklevel=3,**kwargs)
        
    def debug (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        self._log_with_data(level=logging.DEBUG, message=message, data=data, *args, **kwargs)
    def info (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        self._log_with_data(level=logging.INFO, message=message, data=data, *args, **kwargs)
    def warning (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        self._log_with_data(level=logging.WARNING, message=message, data=data, *args, **kwargs)
    def error (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        self._log_with_data(level=logging.ERROR, message=message, data=data, *args, **kwargs)
    def critical (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        self._log_with_data(level=logging.CRITICAL, message=message, data=data, *args, **kwargs)
    
    def blank (self, message:str, data:Optional[Any]=None, *args, **kwargs):
        for _h in self.handlers:
            _h.setFormatter(self._blank_formatter)
        self._log_with_data(level=extra_logging_levels.BLANK.value, message=message, data=data, *args, **kwargs)
        for _h in self.handlers:
            _h.setFormatter(self._log_formatter)
        
    def line (self, length:int= 100, *args, **kwargs):
        for _h in self.handlers:
            _h.setFormatter(self._blank_formatter)
        self.log(level=extra_logging_levels.LINE.value, msg='-'*int(length), *(),stacklevel=3,**kwargs)
        for _h in self.handlers:
            _h.setFormatter(self._log_formatter)

#-------------------------------------------------
#   initialize Log
#-------------------------------------------------

for _level in extra_logging_levels:
    logging.addLevelName(_level.value, _level.name)
    setattr(logging, _level.name, _level.value)
    _arget_method = getattr(log_manager, _level.name.lower())
    setattr(logging.getLoggerClass(), _level.name.lower(), _arget_method)