import Bounds
namespace Chain
variable {t p b : Nat → Nat} {l u a M z d e : Nat} {q : Bool}

theorem tiny (g : Win true t p b a M l u z q) (len : u ≤ l+1) :
    Dry t p l u (M-z) := by
  cases g with
  | stop _ pay => exact .stop (fun i x y => by have := pay i x y; omega)
  | read k lo hi left _ =>
    have := paid left
    exact .read k lo hi (by omega) (.stop (fun i x y => by omega))
      (.stop (fun i x y => by omega))
  | ask => omega

/-- At most four unresolved targets. At each read at most one side can
    still use a question. Either erase it or move it to the root. -/
theorem short (g : Win true t p b a M l u z q) (len : u ≤ l+4)
    (enough : u ≤ l+3 ∨ M ≤ 3*e+2) :
    Dry t p l u (M-z+e) ∨ ∃ k, l < k ∧ k < u ∧ z+a+b k ≤ M ∧
      (M ≤ 3*e+2 → a+b k ≤ e) ∧
      Dry t p l k (M-z+e-(a+b k)) ∧ Dry t p k u (M-z+e-(a+b k)) := by
  induction g with
  | stop _ pay => exact .inl (.stop (fun i x y => by have := pay i x y; omega))
  | @ask l u z k i j left right _ _ =>
    have := paid left
    by_cases cheap : M ≤ 3*e+2 → a+b k ≤ e
    · exact .inr ⟨k,i,j,this,cheap,(dry left).more (by omega),(dry right).more (by omega)⟩
    · have h := (dry left).join (dry right) (by omega) (by omega)
      exact .inl (h.more (by omega))
  | @read l u z q k i j left right il ir =>
    have := paid left
    rcases il (by omega) (by omega) with dl|⟨h,x,y,f,cheap,L,R⟩
    · rcases ir (by omega) (by omega) with dr|⟨h,x,y,f,cheap,L,R⟩
      · exact .inl (.read k i j (by omega) (dl.more (by omega)) (dr.more (by omega)))
      · refine .inr ⟨h,by omega,y,by omega,cheap,?_,R.more (by omega)⟩
        apply Dry.read k i (by omega) (by omega) _ (L.more (by omega))
        by_cases empty : k = l
        · exact .stop (fun i a b => by omega)
        · have c := cheap (by omega)
          exact (tiny left (by omega)).more (by omega)
    · refine .inr ⟨h,x,by omega,by omega,cheap,L.more (by omega),?_⟩
      apply Dry.read k (by omega) j (by omega) (R.more (by omega))
      by_cases empty : k+1 = u
      · exact .stop (fun i a b => by omega)
      · have c := cheap (by omega)
        exact (tiny right (by omega)).more (by omega)

theorem shortGap (len : u ≤ l+4) (enough : u ≤ l+3 ∨ mix t p b a l u ≤ 3*e+2) :
    gap t p b a l u ≤ e := by
  have upper : first t p b a l u ≤ mix t p b a l u + e := by
    apply spec.mp
    have g : Win true t p b a (mix t p b a l u) l u 0 true := optimal
    rcases short g len enough with no|⟨k,i,j,f,_,L,R⟩
    · exact no.play (by omega)
    · exact .ask k i j (L.play (by omega)) (R.play (by omega))
  unfold gap; omega

theorem three (len : u ≤ l+3) : first t p b a l u = mix t p b a l u := by
  have h := shortGap (t:=t) (p:=p) (b:=b) (a:=a) (l:=l) (u:=u) (e:=0)
    (by omega) (.inl len)
  have o := order (t:=t) (p:=p) (b:=b) (a:=a) (l:=l) (u:=u)
  unfold gap at h; omega

theorem four (len : u ≤ l+4) : 3 * first t p b a l u ≤ 4 * mix t p b a l u := by
  have h := shortGap (t:=t) (p:=p) (b:=b) (a:=a) (e:=mix t p b a l u / 3)
    len (.inr (by omega))
  unfold gap at h; omega
end Chain
