from django.db import models

# Create your models here.

class PulseAIAgent(models.Model):
    agent_id = models.IntegerField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.first_name
