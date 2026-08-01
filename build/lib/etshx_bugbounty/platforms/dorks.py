"""Google Dork generator for Bug Bounty reconnaissance."""
from typing import List

DORK_TEMPLATES: dict = {
    "exposed_panels": [
        'site:{domain} inurl:admin intitle:"login"',
        'site:{domain} inurl:administrator',
        'site:{domain} inurl:wp-admin',
        'site:{domain} inurl:phpmyadmin',
        'site:{domain} inurl:cpanel',
        'site:{domain} intitle:"cPanel Login"',
        'site:{domain} inurl:/admin/login',
        'site:{domain} inurl:/administrator/index.php',
    ],
    "sensitive_files": [
        'site:{domain} ext:env',
        'site:{domain} ext:ini',
        'site:{domain} ext:config',
        'site:{domain} ext:log',
        'site:{domain} ext:sql',
        'site:{domain} ext:bak',
        'site:{domain} ext:swp',
        'site:{domain} ext:old',
        'site:{domain} inurl:.env',
        'site:{domain} inurl:.git',
        'site:{domain} filetype:bak',
        'site:{domain} filetype:sql',
        'site:{domain} inurl:config.json',
        'site:{domain} ext:yml OR ext:yaml',
        'site:{domain} ext:xml',
        'site:{domain} ext:json intitle:index.of',
    ],
    "api_endpoints": [
        'site:{domain} inurl:/api/',
        'site:{domain} intitle:"swagger"',
        'site:{domain} inurl:swagger-ui',
        'site:{domain} inurl:api-docs',
        'site:{domain} inurl:graphql',
        'site:{domain} intitle:"GraphQL Playground"',
        'site:{domain} inurl:/openapi.json',
        'site:{domain} inurl:/rest/v1',
        'site:{domain} "api_key" OR "apikey" OR "api-key"',
    ],
    "subdomains": [
        'site:*.{domain} -www',
        'site:*.*.{domain}',
        'site:{domain} -www -mail',
        'site:staging.{domain}',
        'site:dev.{domain}',
        'site:api.{domain}',
        'site:admin.{domain}',
        'site:test.{domain}',
        'site:uat.{domain}',
    ],
    "juicy_info": [
        'site:{domain} "index of /"',
        'site:{domain} intitle:"index of"',
        'site:{domain} intext:"Apache server status"',
        'site:{domain} intext:"phpinfo()"',
        'site:{domain} "parent directory"',
        'site:{domain} intitle:"Apache2 Ubuntu Default Page"',
        'site:{domain} intitle:"IIS Windows Server"',
        'site:{domain} ext:git',
        'site:{domain} ext:svn',
        'site:{domain} ext:hg',
        'site:{domain} ext:zip OR ext:tar OR ext:gz',
        'site:{domain} intext:"sql syntax near" OR intext:"syntax error has occurred" OR intext:"incorrect syntax near" OR intext:"unexpected end of SQL command" OR intext:"ORA-"',
    ],
    "cloud_buckets": [
        'site:s3.amazonaws.com "{domain}"',
        'site:blob.core.windows.net "{domain}"',
        'site:storage.googleapis.com "{domain}"',
        'site:{domain} inurl:s3.amazonaws.com',
        'site:{domain} inurl:firebaseio.com',
    ],
    "third_party_exposure": [
        'site:github.com "{domain}"',
        'site:gitlab.com "{domain}"',
        'site:bitbucket.org "{domain}"',
        'site:pastebin.com "{domain}"',
        'site:jquery.com "{domain}"',
        'site:paste.ubuntu.com "{domain}"',
    ],
    "error_messages": [
        'site:{domain} intext:"error" intext:"sql" intext:"warning"',
        'site:{domain} intext:"fatal error"',
        'site:{domain} intext:"uncaught exception"',
        'site:{domain} intext:"stack trace"',
        'site:{domain} intext:"debug mode"',
    ],
    "idor_xss_lfi": [
        'site:{domain} inurl:id=',
        'site:{domain} inurl:user=',
        'site:{domain} inurl:account=',
        'site:{domain} inurl:page=',
        'site:{domain} inurl:file=',
        'site:{domain} inurl:redirect=',
        'site:{domain} inurl:return=',
        'site:{domain} inurl:cmd=',
        'site:{domain} inurl:exec=',
        'site:{domain} inurl:shell=',
    ],
}


def generate_dorks(domain: str, categories: List[str] = None) -> dict:
    """Generate Google dorks for a given domain.

    Args:
        domain: target domain (e.g., example.com)
        categories: subset of dork categories; default ALL.

    Returns:
        dict mapping category -> list of dork strings.
    """
    if not categories:
        categories = list(DORK_TEMPLATES.keys())
    result = {}
    for cat in categories:
        if cat not in DORK_TEMPLATES:
            continue
        result[cat] = [dork.format(domain=domain) for dork in DORK_TEMPLATES[cat]]
    return result
