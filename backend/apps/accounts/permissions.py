from rest_framework.exceptions import PermissionDenied


def member(request, kind=None):
    membership = getattr(request.user, 'membership', None)
    if membership is None or (kind and membership.organization.kind != kind):
        raise PermissionDenied('Энэ үйлдлийг хийх эрхгүй байна.')
    return membership.organization
