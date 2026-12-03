import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST


def identity(user):
    membership = getattr(user, 'membership', None)
    if membership is None:
        return None
    org = membership.organization
    return {'id': user.id, 'username': user.username, 'organization': {'id': org.id, 'name': org.name, 'kind': org.kind}}


@require_GET
@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})


@require_POST
@csrf_protect
def sign_in(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'detail': 'Хүсэлтийн мэдээлэл буруу байна.'}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({'detail': 'Хүсэлтийн мэдээлэл буруу байна.'}, status=400)
    user = authenticate(request, username=data.get('username'), password=data.get('password'))
    if user is None or identity(user) is None:
        return JsonResponse({'detail': 'Нэвтрэх нэр эсвэл нууц үг буруу байна.'}, status=400)
    login(request, user)
    return JsonResponse(identity(user))


@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return JsonResponse({'ok': True})


@require_GET
def me(request):
    user = identity(request.user) if request.user.is_authenticated else None
    return JsonResponse(user or {'detail': 'Нэвтрэх шаардлагатай.'}, status=200 if user else 401)
