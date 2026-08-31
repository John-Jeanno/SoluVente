"""SoluVente project package.

This module is imported early by Django when the project is loaded.
We use it to apply small runtime workarounds needed for specific runtime
combinations (e.g., Python 3.14 + Django 4.2) that affect template rendering.
"""

# Workaround: Django 4.2's BaseContext.__copy__ uses `copy(super())`, which
# breaks on Python 3.14 because copying a `super()` instance returns a `super`
# object without a `.dicts` attribute. This manifests as:
#   AttributeError: 'super' object has no attribute 'dicts'
# during template rendering of admin change lists (and other inclusion tags).
#
# See: https://github.com/django/django/issues/xxxxx (tracked internally)
try:
    from django.template import context as django_context

    def _basecontext_copy_workaround(self):
        """Safe copy for BaseContext on Python 3.14+.

        Instead of relying on `copy(super())`, we create a shallow copy of the
        instance and explicitly shallow-copy the `.dicts` list.
        """
        duplicate = type(self).__new__(type(self))
        # Copy instance attributes conservatively.
        duplicate.__dict__.update(self.__dict__)

        # Make sure `.dicts` is a new list so modifications on the copy don't
        # affect the original.
        dicts = getattr(self, "dicts", None)
        if dicts is not None:
            duplicate.dicts = list(dicts)

        return duplicate

    django_context.BaseContext.__copy__ = _basecontext_copy_workaround
except Exception:
    # If anything fails, do not prevent the project from starting.
    pass
