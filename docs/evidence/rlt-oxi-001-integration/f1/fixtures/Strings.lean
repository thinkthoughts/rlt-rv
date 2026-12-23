/-! F1 fixture: string and character literals, which a kernel expands into constants the term leaves unnamed. -/
theorem F1.ofList : "ab" = String.ofList ['a', 'b'] := rfl
theorem F1.append : "a" ++ "b" = "ab" := by decide
