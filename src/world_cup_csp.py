import copy

class WorldCupCSP:
    def __init__(self, teams, groups, debug=False):
        """
        Inicializa el problema CSP para el sorteo del Mundial.
        :param teams: Diccionario con los equipos, sus confederaciones y bombos.
        :param groups: Lista con los nombres de los grupos (A-L).
        :param debug: Booleano para activar trazas de depuración.
        """
        self.teams = teams
        self.groups = groups
        self.debug = debug

        # Las variables son los equipos.
        self.variables = list(teams.keys())

        # El dominio de cada variable inicialmente son todos los grupos.
        self.domains = {team: list(groups) for team in self.variables}

    def get_team_confederation(self, team):
        return self.teams[team]["conf"]

    def get_team_pot(self, team):
        return self.teams[team]["pot"]

    def is_valid_assignment(self, group, team, assignment):
        """
        Verifica si asignar un equipo a un grupo viola
        las restricciones de confederación o tamaño del grupo.
        """
        # Obtener equipos ya asignados a este grupo
        teams_in_group = [t for t, g in assignment.items() if g == group]

        # Restricción 1: Tamaño del grupo (máximo 4 equipos)
        if len(teams_in_group) >= 4:
            if self.debug:
                print(f"  [X] Grupo {group} ya tiene 4 equipos")
            return False

        # Restricción 2: No puede haber dos equipos del mismo bombo
        team_pot = self.get_team_pot(team)
        for t in teams_in_group:
            if self.get_team_pot(t) == team_pot:
                if self.debug:
                    print(f"  [X] {team} (Bombo {team_pot}) conflicto con {t} en Grupo {group}")
                return False

        # Restricción 3: Confederaciones (máximo 1, excepto UEFA máximo 2)
        team_conf = self.get_team_confederation(team)
        conf_count = sum(1 for t in teams_in_group if self.get_team_confederation(t) == team_conf)

        if team_conf == "UEFA":
            # UEFA permite hasta 2 equipos por grupo
            if conf_count >= 2:
                if self.debug:
                    print(f"  [X] Grupo {group} ya tiene 2 equipos UEFA")
                return False
        else:
            # Otras confederaciones: máximo 1
            if conf_count >= 1:
                if self.debug:
                    print(f"  [X] Grupo {group} ya tiene equipo de {team_conf}")
                return False

        return True

    def forward_check(self, assignment, domains):
        """
        Propagación de restricciones.
        Debe eliminar valores inconsistentes en dominios futuros.
        Retorna True si la propagación es exitosa, False si algún dominio queda vacío.
        """
        # Hacemos una copia de los dominios actuales para modificarla de forma segura
        new_domains = copy.deepcopy(domains)

        # Para cada variable no asignada, eliminar valores inconsistentes
        for team in self.variables:
            if team in assignment:
                continue  # Saltar variables ya asignadas

            # Filtrar el dominio de esta variable
            valid_groups = []
            for group in new_domains[team]:
                if self.is_valid_assignment(group, team, assignment):
                    valid_groups.append(group)

            new_domains[team] = valid_groups

            # Si algún dominio queda vacío, la propagación falla
            if len(valid_groups) == 0:
                if self.debug:
                    print(f"  [FAIL] Forward check: dominio vacío para {team}")
                return False, new_domains

        return True, new_domains

    def select_unassigned_variable(self, assignment, domains):
        """
        Heurística MRV (Minimum Remaining Values).
        Selecciona la variable no asignada con el dominio más pequeño.
        """
        unassigned_vars = [v for v in self.variables if v not in assignment]

        if not unassigned_vars:
            return None

        # Seleccionar la variable con el dominio más pequeño (MRV)
        min_var = None
        min_domain_size = float('inf')

        for var in unassigned_vars:
            domain_size = len(domains[var])
            if domain_size < min_domain_size:
                min_domain_size = domain_size
                min_var = var

        if self.debug and min_var:
            print(f"  [MRV] Seleccionado: {min_var} con dominio de tamaño {min_domain_size}")

        return min_var

    def backtrack(self, assignment, domains=None):
        """
        Backtracking search para resolver el CSP.
        """
        if domains is None:
            domains = copy.deepcopy(self.domains)

        # Condición de parada: Si todas las variables están asignadas, retornamos la asignación.
        if len(assignment) == len(self.variables):
            return assignment

        # 1. Seleccionar variable con MRV
        var = self.select_unassigned_variable(assignment, domains)
        if var is None:
            return None

        # 2. Iterar sobre sus valores (grupos) posibles en el dominio
        for group in domains[var]:
            # 3. Verificar si es válido
            if self.is_valid_assignment(group, var, assignment):
                # Hacer la asignación
                new_assignment = assignment.copy()
                new_assignment[var] = group

                if self.debug:
                    print(f"[ASSIGN] {var} -> Grupo {group}")

                # Aplicar forward checking
                success, new_domains = self.forward_check(new_assignment, domains)

                if success:
                    # 4. Llamada recursiva
                    result = self.backtrack(new_assignment, new_domains)
                    if result is not None:
                        return result

                # 5. Deshacer la asignación si falla (backtrack implícito)
                if self.debug:
                    print(f"[BACKTRACK] Deshaciendo {var} -> Grupo {group}")

        return None
