import shutil

shutil.copy("/tmp/fr/etc/freeradius/3.0/policy.d/filter", "/etc/freeradius/3.0/policy.d/filter")
t = open("/etc/freeradius/3.0/policy.d/filter").read()
t = t.replace(
    "if ((&User-Name =~ /@/) && (&User-Name !~ /@(.+)\\.(.+)$/))  {",
    "if (false) {  # LAB: permitir realm @duocuc sin punto (FortiLink produccion)",
)
open("/etc/freeradius/3.0/policy.d/filter", "w").write(t)
print("ok")
