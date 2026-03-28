from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

def roles_requis(roles_autorises=[]):
    def decorator(view_func):
        def wrap(request, *args, **kwargs):
            # On vérifie si l'utilisateur appartient à l'un des groupes autorisés
            if request.user.groups.filter(name__in=roles_autorises).exists() or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            else:
                raise PermissionDenied # Renvoie une erreur 403
        return wrap
    return decorator