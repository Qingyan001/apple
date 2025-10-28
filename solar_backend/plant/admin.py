from django.contrib import admin
from .models import Plant, Panel

@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity_mw', 'panel_cols', 'panel_rows', 'create_time')
    search_fields = ('name',)

@admin.register(Panel)
class PanelAdmin(admin.ModelAdmin):
    list_display = ('plant', 'area_code', 'panel_code', 'row_idx', 'col_idx', 'status')
    list_filter = ('plant', 'area_code', 'status')
    search_fields = ('panel_code',)