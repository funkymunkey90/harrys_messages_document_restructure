#-------------------------------------------------
#   Imports
#-------------------------------------------------
from __future__ import annotations

import os
import sys
import re

from threading import Lock
from typing import Optional, Any

import pymupdf
import pymupdf4llm
import fitz
from pypdf import PdfReader
from pypdf.generic import DictionaryObject, IndirectObject

from .log_manager import log_manager

#-------------------------------------------------
#   classes
#-------------------------------------------------

class pdf_manager:
    _instance:Optional["pdf_manager"] = None
    _lock:Lock = Lock()
    
    log:log_manager
    _reader:PdfReader
    _doc:fitz.Document
    _full_text:str|None = None
    
    def __new__(
        cls, 
        *args, 
        **kwargs
    ):
        """Creates a new instance of the 'pdf_manager' class as an object"""  
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    @classmethod
    def get_instance(cls) -> "pdf_manager":
        "Returns a singlton intance of pdf_manager, ensuring only one is creaeted and used through the whole script."
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    def __init__(self, pdf_path: Optional[str] = None):
        if self._initialized:
            return
        self.log = log_manager.get_instance()
        
        if pdf_path is not None:
            self.load_pdf(pdf_path)
        
        self._initialized = True
    
    
    @property
    def number_pages (self):
        if self._reader is None:
            return -1
        else:
            return len(self._reader.pages)
        
        
    @property
    def all_text (self):
        if self._reader is None:
            return ''
        elif self._full_text is None or self._full_text.strip() != '':
            return self._full_text
        else:
            _text_holder = ''
            for _page in self._reader.pages:
                _text_holder += _page.extract_text() + '\n'
            self._full_text = _text_holder
            return _text_holder
                
            
    @property
    def text_by_lines (self):
        if self._reader is None:
            return []
        else:
            _holder = []
            for _page in self._reader.pages:
                _text = _page.extract_text()
                if _text:
                    for _line in _text.splitlines():
                        _holder.append(_line.strip())
            return _holder
        
    
    def load_pdf (self, source_file:str):
        """Loads the source PDF file"""
        if os.path.isfile(source_file) and source_file.endswith('.pdf'):
            _path = os.path.abspath(source_file)
            self._reader = PdfReader(_path)
            self._path = _path
            self.log.info (f"Loaded PDF file : '{_path}'")
    
            
    def get_loaded_metadata (self) -> dict[str,Any]|None:
        """Returns the laoded pdf metadata if able, returns Nonw if not loaded or none can be found."""
        if not self._reader:
            self.log.warning(f"No file is loaded, run 'laod_dpf' first.")
            return None
        self._metadata = self._reader.metadata or {}
        return self._metadata
    
    
    def get_full_text_from_pyMuPDF (self, source_file_path:Optional[str]=None) -> str:
        """Returns the text versions of the loaded PDF using the PyMuPDF module, if source_file_path is left blank, will use same path as loaded in manager."""
        
        _path = source_file_path if source_file_path is not None else self._path
        _full_text:str = ''
        self._pyMuPDF_doc = fitz.open(_path)
        for _p_num in range(self._pyMuPDF_doc.page_count):
            _page = self._pyMuPDF_doc.load_page(_p_num)
            _page_text =_page.get_text("text")
            if isinstance(_page_text, str):
                _lines = _page_text.splitlines()
                _cleaned_text = []
                for _line in _lines:
                    if not re.fullmatch(r'^\s*\d+\s*$', _line.strip()):
                        _cleaned_text.append(_line)
                _full_text += '\n'.join(_cleaned_text)+'\n'
        self._pyMuPDF_doc.close()
        self._pyMuPDF_doc = None
        self._full_text = _full_text
        return _full_text
        
    def get_underlines_text_from_pyMuPDF (self, source_file_path:Optional[str]=None) -> list[str]:
        _pixel_threshold:int = 6
        _path = source_file_path if source_file_path is not None else self._path
        _underlined_text = []
        self._pyMuPDF_doc = fitz.open(_path)
        for _p_num in range(self._pyMuPDF_doc.page_count):
            _page = self._pyMuPDF_doc.load_page(_p_num)
            for _annot in _page.annots():
                if _annot.type[0] == 8:
                    _expanded_rect = _annot.rect + (-_pixel_threshold,-_pixel_threshold,_pixel_threshold,_pixel_threshold)
                    _text = _page.get_textbox(_expanded_rect)
                    if _text:
                        _underlined_text.append(_text.strip())
        self._pyMuPDF_doc.close()
        return _underlined_text
    
    
    def get_pdf_headers (self, source_file_path:Optional[str]=None) -> list[str]:
        
        def _analyse_page_blocks(page):
            _data = page.get_text('dict')
            _page_headers:list[str] = []
            _page_bodies:list[str] = []
            for _block in _data['blocks']:
                if 'lines' in _block:
                    for _line in _block['lines']:
                        for _span in _line['spans']:
                            if _span['size'] > 16 and str(_span["text"]).strip() != '':
                                _page_headers.append(_span["text"].strip())
                            else:
                                _page_bodies.append(_span['text'].strip())
            return _page_headers, _page_bodies
        
        _path = source_file_path if source_file_path is not None else self._path
        self._pyMuPDF_doc = fitz.open(_path)
        _all_headers:list[str] = []
        _all_bodies:list[str] = []
        
        for _p_num in range(self._pyMuPDF_doc.page_count):
            _page = self._pyMuPDF_doc.load_page(_p_num)
            _headers, _bodies = _analyse_page_blocks(_page)
            _all_headers.extend(_headers) 
            _all_bodies.extend(_all_bodies)
        self._pyMuPDF_doc.close()
        return _all_headers
    
    def get_all_page_data (self, source_file_path:Optional[str]=None) -> dict[str,Any]:
        _path = source_file_path if source_file_path is not None else self._path
        self._pyMuPDF_doc = fitz.open(_path)
        _page_data:dict[str,Any] = {}
        for _p_num in range(self._pyMuPDF_doc.page_count):
            _page = self._pyMuPDF_doc[_p_num]
            _page_data[f"page_{_p_num}"] = _page.get_text('dict')
        self._pyMuPDF_doc.close()
        return _page_data
    
    def get_markdown_with_headers (self, source_file_path:Optional[str]=None):
        _path = source_file_path if source_file_path is not None else self._path
        self._pyMuPDF_doc = pymupdf.open(_path)
        _md_text = pymupdf4llm.to_markdown(_path, pages=[0,1,2,3,4,5])
        self._pyMuPDF_doc.close()
        return _md_text