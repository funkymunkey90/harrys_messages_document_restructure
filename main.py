"""_summary_
Returns:
    _type_: _description_
"""
#-------------------------------------------------
#   Imports
#-------------------------------------------------
import os
import sys
import re
from enum import StrEnum, Enum

from datetime import datetime
from typing import Any
from scr import log, pdfman, docman

#-------------------------------------------------
#   Variables
#-------------------------------------------------

source_pdf_file:str = "P:\\github_repos\\harrys_messages_document_restructure\\source\\HARRY'S SHABBAT MESSAGES.pdf"

#-------------------------------------------------
#   Regular Expressions
#-------------------------------------------------

class regex_patterns (StrEnum):
    BLANKLINE = r"^\s*$"
    HEADER = r"^\s*\#(?P<id>\d*)\s(?P<month>\w+)\s+(?P<day>\d+)\s*?\,?\s*(?P<year>\d+)(?P<title>.*)$"

class month_in_year (Enum):
    JANUARY = 1
    JAN = 1
    FEBRUARY = 2
    FEB = 2
    MARCH = 3
    MAR = 3
    APRIL = 4
    APR = 4
    MAY = 5
    JUNE = 6
    JUN = 6
    JULY = 7
    JLY = 7
    AUGUST = 8
    AUG = 8
    SEPTEMBER = 9
    SEP = 9
    SEPT = 9
    OCTOBER = 10
    OCT = 10
    NOVEMBER = 11
    NOV = 11
    DECEMBER = 12
    DEC = 12

def month_to_index (month:str)-> int:
    """converts the month into a number value, returns 0 if not valid"""
    _val = int(month_in_year[month.upper()].value) if month.upper() in month_in_year.__members__ else 0
    return _val


def extract_pdf_data (source_text:str) -> dict[str,Any]:
    
    _header_matches = re.finditer(regex_patterns.HEADER, source_text, flags=re.IGNORECASE|re.MULTILINE)
    _text_chunk_data:dict[str,Any] = {}
    if _header_matches is not None:
        _curr_header_start_idx:int = 0
        _last_headaer_start_idx:int = -1
        _last_chunk_key:str|None = None
        for _match_count, _match in enumerate(_header_matches):
            _match_data = _match.groupdict()
            _match_data['id'] = int(_match_data['id'])
            _match_data['day'] = int(_match_data['day'])
            _match_data['year'] = int(_match_data['year'])
            _match_data['title'] = str(_match_data['title']).strip()
            _match_data['span'] = _match.span()
            _match_data['index_in_file'] = int(_match_count + 1)
            _month = int(month_to_index(_match_data.get('month', 0)))
            try:
                _match_data['datetime'] = datetime(
                    year=int(_match_data['year']),
                    month=_month,
                    day = int(_match_data['day'])
                )
            except Exception as e:
                # catch any month abreviations not lised in month_in_year enum
                print (_match_data.get('month', 0), _month, e)
            # capture current text block
            _curr_header_start_idx = _match.span()[0]
            if _curr_header_start_idx != _last_headaer_start_idx :
                _last_headaer_start_idx = _curr_header_start_idx
                if _last_chunk_key is not None:
                    _last_chunk_text = source_text[_text_chunk_data[_last_chunk_key]['span'][0]:_match.span()[0]-1]
                    _text_chunk_data[_last_chunk_key]['text'] = _last_chunk_text.strip()                    
            _chunk_name = f'chunk_{len(_text_chunk_data.keys())+1}'
            _text_chunk_data[_chunk_name] = _match_data
            _last_chunk_key = _chunk_name
        # capture last text block in loop
        if len(_text_chunk_data.keys()) >= 1:
            if _last_chunk_key is not None:
                _last_chunk_text = source_text[_text_chunk_data[_last_chunk_key]['span'][0]:]
                _text_chunk_data[_last_chunk_key]['text'] = _last_chunk_text.strip()

        # clean and verify title and text
        _key_list = list(_text_chunk_data.keys())
        for _i in range (len(_key_list)):
            #if _i >= 22 : break
            _curr_chunk = _text_chunk_data[_key_list[_i]]
            _curr_chunk_text = _curr_chunk['text'] or None
            if _curr_chunk_text is not None and isinstance(_curr_chunk_text, str):
                _title_text_parts = []
                _active_title:bool = False
                _split_lines = _curr_chunk_text.splitlines()
                _first_blank_line_index:int = -1
                for _line_counter, _line in enumerate(_split_lines):
                    if _active_title ==False:
                        _title_start = re.compile(regex_patterns.HEADER,flags=re.IGNORECASE|re.MULTILINE).search(_line)
                        if _title_start is not None:
                            _active_title = True
                            _title_text_parts.append(_title_start.groupdict()['title'].strip())
                    elif _active_title == True:
                        _blank_line = re.compile(regex_patterns.BLANKLINE, flags=re.IGNORECASE|re.MULTILINE).search(_line)
                        if _blank_line is not None:
                            _first_blank_line_index = _line_counter
                            break
                        else:
                            _title_text_parts.append(_line.strip())
                if len(_title_text_parts) >= 1:
                    _new_title = ' '.join([str(_p).strip() for _p in _title_text_parts])
                    _curr_chunk['title'] = _new_title
                    _curr_chunk['text'] = '\n'.join(_split_lines[_first_blank_line_index:])
                else:
                    print (_i, _title_text_parts)
                
    else:
        log.info ("No mathes found in text")
    return _text_chunk_data
        
#-------------------------------------------------
#   initialize Script
#-------------------------------------------------

if __name__ == "__main__":
    start_time = datetime.now()
    log.critical ("Start of script")
    
    pdfman.load_pdf(source_pdf_file)
    
    log.debug ("PDF metadata", data=pdfman.get_loaded_metadata())
    log.debug (f"number of pages: [{pdfman.number_pages}]")
    _pdf_text = pdfman.get_full_text_from_pyMuPDF(source_pdf_file)
    log.info (f"number of lines in text : [{len(_pdf_text.splitlines())}]")
    log.line()
    log.info ("Looking for header patterns in text : [month] [day] [year] - [title]")
    
    _text_chunk_data = extract_pdf_data(_pdf_text)
    
    # sort found chunks by date
    _sorted_chunks = dict(sorted(_text_chunk_data.items(), key = lambda item: item[1]['datetime'] ))
    
    log.line()
    #_exclude_keys = ['text', 'span', 'month', 'day', 'year']
    _exclude_keys = ['text']
    log.info (f"found a total number of headers : [{len(_sorted_chunks.keys())}]")
    
    # create word document
    _title:str = "Harry's Shabbat Messages"
    _new_document = docman.new_document()
    docman.set_core_properties(
        title = _title,
        author = '',
        subject = _title
    )
    for _chunk_name, _chunk_data in _sorted_chunks.items():
        log.debug(f"{_chunk_name}", data={_k:_v for _k, _v in _chunk_data.items() if _k.lower() not in _exclude_keys})
        if all(_k in _chunk_data.keys() for _k in ['id', 'title', 'text', 'datetime']):
            _date_time = _chunk_data['datetime']
            if isinstance(_date_time, datetime):
                _date_time = _date_time.strftime("%B %d, %Y")
            _cleaned_title:str = _chunk_data['title']
            if _cleaned_title.startswith('- ') or _cleaned_title.startswith('– '):
                _cleaned_title = _cleaned_title[2:]
            _new_title = f" #{_chunk_data['id']} {_date_time} - {_cleaned_title} :"
            docman.add_heading(_new_title)
            docman.add_paragraph(_chunk_data['text'].strip())
            docman.add_page_break()
    
    # save word document
    _output_path:str = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'output'))
    os.makedirs(_output_path, exist_ok=True)    
    _output_file_path:str = os.path.abspath(os.path.join(_output_path, "Harrys_Shabbat_Messages.docx"))
    #docman.save(_output_file_path)
        
        
    end_time = datetime.now()
    log.critical (f"Script completed, total run time : {(end_time - start_time).total_seconds()} seconds.")