import re
import requests


def get_results(url, query, logger, f="json"):
    """Generates template for contingent question

    Parameters
    ----------
    url : str
        url of query service
    query : str
        SPARQL query
    logger : logging.Logger
        Log object
    f : string
        request output format
    Returns
    -------
    output : list[]
        query results
    """
    output = []
    headers = {'User-Agent': 'Templet - Wikidata Autocomplete Search', 
               'From': 'Autocompletando preguntas sobre Wikidata - Memoria de Pregrado - franpss@gmail.com'}
    r = requests.get(url, params = {'format': f, 'query': query}, headers=headers)
    try:
        data = r.json()   
        if "vars" in data["head"]:
            vars_list = data["head"]["vars"]
            for item in data["results"]["bindings"]:
                row = []
                for var in vars_list:
                    if var in item:
                        row.append(item[var])
                    else: 
                        row.append({})
                output.append(row)
        if "boolean" in data:
            return data
        logger.info(f"Successfully obtained results of query: {query}")
        return output
    except:
        logger.error(f"Couldn't obtain results of query: {query}")
        return []
    
def get_props_qualif(url, query, logger, f="json"):
    """Gets properties/qualifiers that identify the mentions/entities of the QAWiki question/query.

    Parameters
    ----------
    url : str
        url of query service
    query : str
        SPARQL query
    logger : logging.Logger
        Log object
    f : string
        request output format
    Returns
    -------
    output : list[]
        query results
    """
    logger.info(f"Getting mentions and entities from question in QAWiki")
    try:
        r = requests.get(url, params = {'format': f, 'query': query})
        data = r.json()
        data_copy = data["results"]["bindings"].copy()
        for item in data_copy:
            item["mention"] = item["mention"]["value"]
            item["entity"] = item["entity"]["value"]
        logger.info(f"Successfully obtained mentions and entities from question in QAWiki")
        return sorted(data_copy, key=lambda d: len(d['mention']), reverse=True) 
    except:
        logger.error(f"Couldn't obtain mentions and entities from question in QAWiki. Query: {query}")
        return []

def get_wikidata_entities(lang, data, wikidata_search, logger):
    """Gets Wikidata entities from API."""

    items = []
    data = (data or "").strip()
    lang = lang or "en"

    if not data:
        return items

    headers = {
        "User-Agent": (
            "Templet/1.0 "
            "(https://github.com/franpss/qa-autocomplete)"
        ),
        "Accept": "application/json",
    }

    params = {
        "action": "wbsearchentities",
        "search": data,
        "language": lang,
        "format": "json",
    }

    try:
        url = wikidata_search.split("?", 1)[0]

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15,
        )
        response.raise_for_status()

        response_json = response.json()

        if "error" in response_json:
            logger.error(
                "Wikidata API error: %s",
                response_json["error"],
            )
            return items

        for item in response_json.get("search", []):
            item_data = {
                "value": item["id"],
                "label": (
                    item.get("match", {}).get("text")
                    or item.get("label")
                    or item["id"]
                ),
                "desc": item.get("description"),
            }
            items.append(item_data)

        logger.info(
            "Successfully fetched %d Wikidata entities",
            len(items),
        )

    except requests.RequestException as e:
        logger.error("Wikidata HTTP request failed: %s", e)

    except (ValueError, KeyError, TypeError) as e:
        logger.error("Invalid Wikidata API response: %s", e)

    return items


def get_qawiki_question_query(question_id, qawiki_endpoint, logger):
    """Gets SPARQL query for a question_id from QAWiki.

    Parameters
    ----------
    question_id : str
        QID of question in QAWiki
    qawiki_endpoint : str
        QAWiki endpoint url
    logger : logging.Logger
        Log object
    Returns
    -------
    qawiki_query : str
        question SPARQL query 
    """
    try:
        question_query = """SELECT ?x WHERE {{VALUES ?q {{ wd:{} }} ?q wdt:P11 ?x}}"""
        query_f = question_query.format(question_id)
        qawiki_results =  get_results(qawiki_endpoint, query_f, logger)
        qawiki_query = qawiki_results[0][0]["value"] 
        logger.info(f"Successfully obtained original SPARQL query for question {question_id}")
        return qawiki_query
    except:
        logger.error(f"Couldn't obtain original SPARQL query for question {question_id}")
        return None
        
