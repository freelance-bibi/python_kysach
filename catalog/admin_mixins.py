from django.contrib.admin.widgets import RelatedFieldWidgetWrapper


# убираем у связанных полей кнопки + / карандаш / крестик:
# они открывают всплывающее окно, и после сохранения там остаётся белый экран
class NoPopupMixin:
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        widget = getattr(formfield, 'widget', None)
        if isinstance(widget, RelatedFieldWidgetWrapper):
            widget.can_add_related = False
            widget.can_change_related = False
            widget.can_delete_related = False
            widget.can_view_related = False
        return formfield
