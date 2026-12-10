"""Entrada da automação de Sub exames, sem salvar."""
import sys

if __name__ == '__main__':
    if '--inspecionar' in sys.argv:
        from preparar import main
    else:
        from preencher import main
    try:
        main()
    except KeyboardInterrupt:
        print('\nExecução interrompida. Confira a tela antes de retomar.')
        sys.exit(130)
    except Exception as erro:
        print(f'Não foi possível concluir: {erro}', file=sys.stderr)
        sys.exit(1)
