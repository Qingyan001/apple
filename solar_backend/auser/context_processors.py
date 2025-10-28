from django.conf import settings

def simpleui_brand(request):
    return {
        'SITE_TITLE': getattr(settings, 'SIMPLEUI_SITE_TITLE', '后台'),
        'SITE_HEADER': getattr(settings, 'SIMPLEUI_SITE_HEADER', '后台'),
    }