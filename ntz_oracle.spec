# Monta a versão pronta para Windows: python -m PyInstaller --noconfirm ntz_oracle.spec
a = Analysis(["ntz_oracle.pyw"], datas=[("oracle/*.json", "oracle"), ("oracle/*.ps1", "oracle"), ("oracle/motor.lua", "oracle"), ("motor", "motor"), ("oracle/idiomas/*.json", "oracle/idiomas"),
                                        ("perfis/*.json", "perfis"), ("licencas/*", "licencas"), ("LICENSE", "."), ("NOTICE.md", ".")],
             excludes=["PIL", "numpy", "unittest", "pydoc"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="NTZ Oracle", console=False, upx=False, icon="recursos/icone.ico")
COLLECT(exe, a.binaries, a.datas, name="NTZ Oracle", upx=False)
