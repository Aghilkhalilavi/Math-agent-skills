/- Translation of the Noto bundle's math-logician/references/blueprint-example.json. -/
namespace NotoBlueprint

universe u
variable {α : Type u} {P Q R : α → Prop} {a : α}

theorem L1 (hPQ : ∀ x, P x → Q x) (hPa : P a) : Q a :=
  hPQ a hPa

theorem L2 (hQR : ∀ x, Q x → R x) (fromL1 : Q a) : R a :=
  hQR a fromL1

theorem L3 (fromL1 : Q a) (fromL2 : R a) : Q a ∧ R a :=
  And.intro fromL1 fromL2

theorem blueprint
    (hPQ : ∀ x, P x → Q x) (hQR : ∀ x, Q x → R x) (hPa : P a) :
    Q a ∧ R a := by
  have hL1 : Q a := L1 hPQ hPa
  have hL2 : R a := L2 hQR hL1
  exact L3 hL1 hL2

end NotoBlueprint

#check NotoBlueprint.blueprint
#print axioms NotoBlueprint.L1
#print axioms NotoBlueprint.L2
#print axioms NotoBlueprint.L3
#print axioms NotoBlueprint.blueprint
