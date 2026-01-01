#-------------------------------------------------
#   Imports
#-------------------------------------------------
from __future__ import annotations

import os
import sys

from threading import Lock
from typing import Optional, Any

from docx import Document
from docx.document import Document as DocumentObject

from .log_manager import log_manager

#-------------------------------------------------
#   classes
#-------------------------------------------------

class doc_manager:
    _instance:Optional["doc_manager"] = None
    _lock:Lock = Lock()
    
    log:log_manager
    _document:DocumentObject|None
    _file_path:str|None
    
    def __new__(cls):
        """Creates a new instance of the 'doc_manager' class as an object"""  
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
                cls._instance._document = None
                cls._instance._file_path = None
            return cls._instance
    
    @classmethod
    def get_instance(cls) -> "doc_manager":
        "Returns a singlton intance of doc_manager, ensuring only one is creaeted and used through the whole script."
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
        
    def __init__(self):
        if self._initialized:
            return
        self.log = log_manager.get_instance()
        
        self._initialized = True
        
    @property
    def document(self) -> Optional[DocumentObject]:
        self._require_document()
        return self._document

    @property
    def file_path(self) -> Optional[str]:
        return self._file_path
    
    
    def _require_document(self):
        if self._document is None:
            raise RuntimeError("No active document loaded or created")
        
        
    def new_document(self):
        self._document = Document()
        self._file_path = None
        
        
    def save(self, file_path:str|None=None):
        if self._document is None:
            raise RuntimeError("No active docuemnt to save.")
        if file_path is not None:
            self._file_path = os.path.abspath(file_path)
        if self._file_path is None:
            raise RuntimeError("No file path specified for save.")
        try:
            self._document.save(self._file_path)
        except Exception as e:
            print (e)


    def set_core_properties(self, **properties):
        """
        Set core document properties.
        Example: title, author, subject, comments
        """
        self._require_document()
        if self._document is not None:
            core = self._document.core_properties

            for key, value in properties.items():
                if hasattr(core, key):
                    setattr(core, key, value)


    def add_heading(self, text: str, level: int = 0):
        """Add a heading object."""
        self._require_document()
        if self._document is not None:
            self._document.add_heading(text, level=level)


    def add_paragraph(self, text: str, style: str | None = None):
        """add paragraph text."""
        self._require_document()
        if self._document is not None:
            return self._document.add_paragraph(text, style=style)


    def add_page_break(self):
        """Insert a hard page break at the current position."""
        self._require_document()
        if self._document is not None:
            self._document.add_page_break()