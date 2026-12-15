{{- define "freshmart.name" -}}freshmart{{- end -}}
{{- define "freshmart.labels" -}}
app.kubernetes.io/name: {{ include "freshmart.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
