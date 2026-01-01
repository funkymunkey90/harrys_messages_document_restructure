from .log_manager import log_manager
from .pdf_manager import pdf_manager
from .docx_manager import doc_manager

log:log_manager = log_manager.get_instance()
pdfman:pdf_manager = pdf_manager.get_instance()
docman:doc_manager = doc_manager.get_instance()