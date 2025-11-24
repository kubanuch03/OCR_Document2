from django.db import models

# Create your models here.
from django.db import models
from django.utils.translation import gettext_lazy as _


from api.env_config import CLASSIFY_CHOOSE



class GlobalSettings(models.Model):
    classify_document = models.CharField(choices=CLASSIFY_CHOOSE, default="n8n", verbose_name='classify_document')
    
    
    
    def __str__(self):
        return f"{self.classify_document}"
    

    class Meta:
        verbose_name = _("Глобальные Настройки")
        verbose_name_plural = _("Глобальные Настройки")