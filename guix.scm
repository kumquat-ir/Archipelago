(use-modules (guix packages)
             (guix git)
             ((guix licenses) #:prefix license:)
             (hellfall build-system apworld)
             (hellfall packages archipelago))

(define-public archipelago-world-vision-soft-reset
  (package
   (name "archipelago-world-vision-soft-reset")
   (version "dev")
   (source (git-checkout (url (dirname (current-filename)))))
   (build-system apworld-build-system)
   (arguments (list
               #:world-id "vision_soft_reset"
               #:world-tests? #f))
   (home-page "https://github.com/kumquat-ir/Archipelago")
   (synopsis "Archipelago world for Vision Soft Reset")
   (description "Archipelago world for Vision Soft Reset")
   (license license:expat)))

archipelago-world-vision-soft-reset
