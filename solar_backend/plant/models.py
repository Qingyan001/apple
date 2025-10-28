from django.core.validators import MinValueValidator
from django.db import models

from auser.models import User


class Plant(models.Model):
    name = models.CharField('电站名称', max_length=100, unique=True)
    capacity_mw = models.DecimalField('装机容量(MW)', max_digits=6, decimal_places=2, validators=[MinValueValidator(0)])
    latitude = models.DecimalField('纬度', max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField('经度', max_digits=9, decimal_places=6, null=True, blank=True)
    panel_cols = models.PositiveIntegerField('组件列数', validators=[MinValueValidator(1)])
    panel_rows = models.PositiveIntegerField('组件行数', validators=[MinValueValidator(1)])
    create_time = models.DateTimeField('创建时间', auto_now_add=True)

    org = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='所属公司',
        limit_choices_to={'role': 'org'},  # 只允许选公司管理员
        related_name='plants'
    )

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'plant_plant'
        verbose_name = '电站'
        verbose_name_plural = '电站'
        permissions = [
            ("can_export_data", "可以导出数据"),
            ("can_view_analytics", "可以查看分析数据"),
        ]


class Panel(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, verbose_name='所属电站')
    area_code = models.CharField('区域编号', max_length=20)
    panel_code = models.CharField('组件编号', max_length=30)
    col_idx = models.PositiveIntegerField('列序号', validators=[MinValueValidator(1)])
    row_idx = models.PositiveIntegerField('行序号', validators=[MinValueValidator(1)])
    status = models.CharField('状态', max_length=20, default='OK')
    create_time = models.DateTimeField('创建时间', auto_now_add=True)


    class Meta:
        db_table = 'plant_panel'
        unique_together = ('plant', 'area_code', 'panel_code')
        verbose_name = '光伏板'
        verbose_name_plural = '光伏板'
        permissions = [
            ("can_export_panel_data", "可以导出光伏板数据"),
        ]

    def __str__(self):
        return f"{self.plant.name}-{self.panel_code}"